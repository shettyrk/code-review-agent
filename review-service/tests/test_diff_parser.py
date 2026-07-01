from app.pipeline.diff_parser import parse_unified_diff


def test_parse_unified_diff_tracks_added_lines() -> None:
    diff = """diff --git a/app.py b/app.py
index 111..222 100644
--- a/app.py
+++ b/app.py
@@ -1,2 +1,4 @@
 def add(a, b):
+    if a is None:
+        return b
     return a + b
"""

    files = parse_unified_diff(diff, [{"filename": "app.py", "additions": 2, "deletions": 0}])

    assert len(files) == 1
    assert files[0].path == "app.py"
    assert files[0].added_lines == [2, 3]
