#!/usr/bin/env bash
set -euo pipefail

if [ -f "astro.config.mjs" ] || [ -f "astro.config.ts" ]; then
  echo "Astro project already exists here."
  exit 1
fi

create_astro=(npm create --yes astro@latest . -- --template minimal --install --typescript strict --skip-houston --no-git --yes)

if [ -n "$(ls -A . 2>/dev/null)" ]; then
  echo "Working around Astro's empty directory requirement..."

  TEMP_DIR=".astro-init-tmp"
  rm -rf "$TEMP_DIR"
  mkdir -p "$TEMP_DIR"

  (cd "$TEMP_DIR" && "${create_astro[@]}")

  shopt -s dotglob
  mv "$TEMP_DIR"/* .
  shopt -u dotglob

  rmdir "$TEMP_DIR"
else
  "${create_astro[@]}"
fi

npm exec -- astro add tailwind --yes

npm install -D @tailwindcss/typography

node <<'EOF'
const fs = require("fs");
const configPath = fs.existsSync("astro.config.mjs") ? "astro.config.mjs" : "astro.config.ts";
const config = fs.readFileSync(configPath, "utf8");
fs.writeFileSync(configPath, config.replace(/^[ \t]*\/\/ https:\/\/astro\.build\/config\/?[ \t]*\r?\n/gm, ""));

const globalCssPath = "src/styles/global.css";

if (fs.existsSync(globalCssPath)) {
  const pluginLine = "@plugin '@tailwindcss/typography';";
  const css = fs.readFileSync(globalCssPath, "utf8");

  if (!css.includes(pluginLine)) {
    fs.writeFileSync(globalCssPath, `${css.trimEnd()}\n${pluginLine}\n`);
  }
}
EOF

npm install -D @astrojs/check typescript eslint @eslint/js typescript-eslint eslint-plugin-astro prettier prettier-plugin-astro husky lint-staged systomic stylelint postcss-html

cat > stylelint.config.mjs << 'EOF'
const config = {
  extends: ['systomic/configs/stylelint.mjs'],
  overrides: [{ files: ['**/*.astro'], customSyntax: 'postcss-html' }],
};

export default config;
EOF

cat > eslint.config.mjs << 'EOF'
import js from '@eslint/js';
import tseslint from 'typescript-eslint';
import astro from 'eslint-plugin-astro';
import systomic from 'systomic';
import recommended from 'systomic/configs/recommended.json' with { type: 'json' };
import suggestions from 'systomic/configs/suggestions.json' with { type: 'json' };

const classAttributes = ['className', 'class', 'class:list'];

const systomicRules = Object.fromEntries(
  Object.entries({ ...recommended.rules, ...suggestions.rules }).map(([name, severity]) => {
    const schema = systomic.rules[name.replace('systomic/', '')].meta.schema;
    const options = Array.isArray(schema) ? schema[0] : schema;
    return [name, options?.properties?.attributes ? [severity, { attributes: classAttributes }] : severity];
  })
);

export default [
  js.configs.recommended,
  ...tseslint.configs.recommended,
  ...astro.configs.recommended,
  { rules: {
    '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
    '@typescript-eslint/no-explicit-any': 'error',
  }},
  {
    files: ['src/**/*.{astro,js,jsx,ts,tsx}'],
    plugins: { systomic },
    settings: {
      systomic: {
        alias: { '@/': 'src/' },
        packages: [],
        stylesheets: ['src/styles/*.css'],
      },
    },
    rules: systomicRules,
  },
  { ignores: ['dist/', 'node_modules/', '.astro/'] },
];
EOF

cat > .prettierrc << 'EOF'
{
  "semi": true,
  "singleQuote": true,
  "tabWidth": 2,
  "trailingComma": "es5",
  "plugins": ["prettier-plugin-astro"],
  "overrides": [{ "files": "*.astro", "options": { "parser": "astro" }}]
}
EOF

cat > .prettierignore << 'EOF'
dist/
node_modules/
.astro/
*.lock
EOF

node -e '
const fs = require("fs");
const pkg = JSON.parse(fs.readFileSync("package.json", "utf8"));
pkg.scripts = pkg.scripts || {};
pkg.scripts.lint = "eslint . && stylelint \"src/**/*.{css,astro}\" --allow-empty-input";
pkg.scripts.typecheck = "astro check";
pkg.scripts["lint:fix"] = "eslint . --fix && stylelint \"src/**/*.{css,astro}\" --allow-empty-input --fix";
pkg.scripts.format = "prettier --write .";
pkg.scripts["format:check"] = "prettier --check .";
pkg.scripts.prepare = "husky";
pkg["lint-staged"] = {
  "*.{js,jsx,ts,tsx}": ["eslint --fix", "prettier --write"],
  "*.astro": ["eslint --fix", "stylelint --fix", "prettier --write"],
  "*.css": ["stylelint --fix", "prettier --write"],
  "*.{json,md}": ["prettier --write"]
};
fs.writeFileSync("package.json", JSON.stringify(pkg, null, 2) + "\n");
'

npm exec husky init
cat > .husky/pre-commit << 'EOF'
if command -v lint-staged >/dev/null 2>&1; then
  exec lint-staged
fi

exec nix develop --command npm exec lint-staged
EOF
chmod +x .husky/pre-commit

if ! grep -q "Astro ready:" .envrc 2>/dev/null; then
  cat >> .envrc << 'EOF'

if [ -f package.json ] && [ ! -d node_modules ]; then
  echo "Installing dependencies..."
  npm install
fi

if [ -f astro.config.mjs ] || [ -f astro.config.ts ]; then
  echo "Astro ready: dev | build | preview | lint | typecheck | format"
fi
EOF
fi

npx -y skills add Nutlope/hallmark --skill hallmark -y || echo "warning: hallmark skill install failed; retry with: npx -y skills add Nutlope/hallmark --skill hallmark -y"

echo "Astro project ready with Tailwind CSS, the playbook checks, and the hallmark design skill"
