package com.aireview.backend.github;

import com.auth0.jwt.JWT;
import com.auth0.jwt.algorithms.Algorithm;
import com.aireview.backend.config.GitHubAppProperties;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.StringReader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.PrivateKey;
import java.security.interfaces.RSAPrivateKey;
import java.time.Instant;
import java.util.Date;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.bouncycastle.asn1.pkcs.PrivateKeyInfo;
import org.bouncycastle.openssl.PEMKeyPair;
import org.bouncycastle.openssl.PEMParser;
import org.bouncycastle.openssl.jcajce.JcaPEMKeyConverter;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;

@Component
public class GitHubAppTokenProvider {
    private final GitHubAppProperties properties;
    private final RestClient restClient;
    private final ObjectMapper objectMapper;
    private final Map<Long, InstallationToken> cache = new ConcurrentHashMap<>();
    private volatile PrivateKey cachedPrivateKey;

    public GitHubAppTokenProvider(
            GitHubAppProperties properties,
            RestClient.Builder restClientBuilder,
            ObjectMapper objectMapper
    ) {
        this.properties = properties;
        this.restClient = restClientBuilder.baseUrl(properties.apiBaseUrl()).build();
        this.objectMapper = objectMapper;
    }

    public String installationToken(long installationId) {
        InstallationToken token = cache.get(installationId);
        if (token != null && token.expiresAt().isAfter(Instant.now().plusSeconds(60))) {
            return token.token();
        }
        InstallationToken fresh = createInstallationToken(installationId);
        cache.put(installationId, fresh);
        return fresh.token();
    }

    private InstallationToken createInstallationToken(long installationId) {
        String response = restClient.post()
                .uri("/app/installations/{installationId}/access_tokens", installationId)
                .headers(headers -> {
                    headers.setBearerAuth(appJwt());
                    headers.setAccept(Lists.githubJson());
                    headers.set("X-GitHub-Api-Version", "2022-11-28");
                })
                .contentType(MediaType.APPLICATION_JSON)
                .body("{}")
                .retrieve()
                .body(String.class);
        try {
            JsonNode root = objectMapper.readTree(response);
            return new InstallationToken(
                    root.path("token").asText(),
                    Instant.parse(root.path("expires_at").asText())
            );
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to parse GitHub installation token response", ex);
        }
    }

    private String appJwt() {
        Instant now = Instant.now();
        Algorithm algorithm = Algorithm.RSA256(null, (RSAPrivateKey) privateKey());
        return JWT.create()
                .withIssuer(properties.appId())
                .withIssuedAt(Date.from(now.minusSeconds(60)))
                .withExpiresAt(Date.from(now.plusSeconds(9 * 60)))
                .sign(algorithm);
    }

    private PrivateKey privateKey() {
        if (cachedPrivateKey != null) {
            return cachedPrivateKey;
        }
        try {
            String pem = Files.readString(Path.of(properties.privateKeyPath()));
            try (PEMParser parser = new PEMParser(new StringReader(pem))) {
                Object object = parser.readObject();
                JcaPEMKeyConverter converter = new JcaPEMKeyConverter();
                if (object instanceof PEMKeyPair keyPair) {
                    cachedPrivateKey = converter.getPrivateKey(keyPair.getPrivateKeyInfo());
                    return cachedPrivateKey;
                }
                if (object instanceof PrivateKeyInfo privateKeyInfo) {
                    cachedPrivateKey = converter.getPrivateKey(privateKeyInfo);
                    return cachedPrivateKey;
                }
            }
            throw new IllegalArgumentException("Unsupported GitHub App private key format");
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to load GitHub App private key", ex);
        }
    }

    private record InstallationToken(String token, Instant expiresAt) {
    }
}

