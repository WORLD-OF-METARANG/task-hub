import fs from "node:fs";
import { registerHooks } from "node:module";
import { fileURLToPath } from "node:url";

registerHooks({
  load(url, context, nextLoad) {
    if (url.startsWith("file://") && url.endsWith(".json")) {
      const raw = fs.readFileSync(fileURLToPath(url), "utf8");
      return {
        shortCircuit: true,
        format: "module",
        source: `export default ${raw};`,
      };
    }
    return nextLoad(url, context);
  },
});
