import { defineConfig } from "astro/config";
export default defineConfig({
  site: "https://runchengxie.github.io",
  base: "/ai-passport-deepseek-maid",
  trailingSlash: "always",
  output: "static",
  build: { inlineStylesheets: "never" },
});
