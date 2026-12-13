// Muse 발행 경로(GitHub MCP)는 바이너리 파일을 올릴 수 없어, 이미지를 image-sources/ 아래 .b64 텍스트로 커밋하고 빌드 전에 public/으로 복원한다.
import { readdirSync, readFileSync, writeFileSync, existsSync, mkdirSync } from "node:fs";
import path from "node:path";
function walk(srcDir, outDir) {
  if (!existsSync(srcDir)) return;
  mkdirSync(outDir, { recursive: true });
  for (const entry of readdirSync(srcDir, { withFileTypes: true })) {
    if (entry.isDirectory()) walk(path.join(srcDir, entry.name), path.join(outDir, entry.name));
    else if (entry.name.endsWith(".b64")) {
      const target = path.join(outDir, entry.name.slice(0, -4));
      writeFileSync(target, Buffer.from(readFileSync(path.join(srcDir, entry.name), "utf8").trim(), "base64"));
      console.log(`이미지 복원: ${target}`);
    }
  }
}
walk("image-sources/posts", "public/images/posts");
