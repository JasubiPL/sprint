#!/bin/sh
# Empaca la librería de Supabase en web/js/supabase.js. uso: sh tools/web/supabase.sh [versión]
set -e
v=${1:-2.121.0};out=$(cd "$(dirname "$0")/../../web/js" && pwd)/supabase.js;d=$(mktemp -d);cd "$d"
npm init -y >/dev/null;npm i --silent "@supabase/supabase-js@$v" esbuild
echo "export {createClient} from '@supabase/supabase-js'" > sb.js
npx esbuild sb.js --bundle --minify --format=esm --platform=browser --target=es2022 --legal-comments=none --banner:js="// @supabase/supabase-js $v, licencia MIT. Generado con tools/web/supabase.sh" --outfile="$out"
