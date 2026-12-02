#!/usr/bin/env sh
set -eu

# Top OMP plugin marketplaces
MARKETPLACES="
anthropics/claude-plugins-official
obra/superpowers-marketplace
casonadams/omp-plugins
sethforprivacy/omp-plugins
trozzelle/omp-plugins
luobochuanqi/omp-extensions
allentv/omp-plugins
DusKing1/omp-plugins
auliabismar/ompimpa
danielmiessler/marketplace
"

for repo in $MARKETPLACES; do
  omp plugin marketplace add "$repo" || true
done

cd "$HOME/.omp/plugins"
bun install

# Install request- & context-saving marketplace plugins
omp plugin install skill-discovery@allentv-omp-plugins || true
