# GitHub App Setup

Create a GitHub App from GitHub developer settings.

## Webhook

- Webhook URL: `https://<your-domain>/api/github/webhook`
- Webhook secret: set the same value as `GITHUB_WEBHOOK_SECRET`
- SSL verification: enabled

## Repository Permissions

- Metadata: read
- Contents: read
- Pull requests: write
- Issues: write

`Issues: write` is required because GitHub pull request conversation comments are issue comments. Inline review comments use the pull request review API.

## Events

Subscribe to:

- Pull request
- Pull request review comment
- Installation
- Installation repositories

The backend actively enqueues reviews for:

- `pull_request.opened`
- `pull_request.synchronize`
- `pull_request.reopened`

Other events are stored or ignored according to the handler logic.

## Private Key

Generate a private key for the app and mount it into the backend container. GitHub may provide PKCS#1 or PKCS#8 PEM files; the backend supports both through Bouncy Castle.

## Local Webhooks

For local development, expose the backend with a tunnel such as `ngrok` and use:

```text
https://<ngrok-host>/api/github/webhook
```

Keep the webhook secret stable while testing retries, because the signature verification uses the raw request body.

