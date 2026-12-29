#!/bin/sh
# Regroupe three.js et src/ en un seul fichier. Necessite : npm i --no-save three@0.188.0 esbuild
npx esbuild src/main.js --bundle --minify --format=iife --target=es2020 --outfile=assets/3d/portfolio3d.js
