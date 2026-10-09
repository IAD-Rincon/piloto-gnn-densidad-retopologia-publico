#!/bin/zsh
# uso: con_limite.sh <segundos> <comando...>  — mata el comando si excede el límite
lim=$1; shift
"$@" & pid=$!
( /bin/sleep $lim; kill -9 $pid 2>/dev/null && echo "LIMITE_DE_TIEMPO ${lim}s" ) & vig=$!
wait $pid 2>/dev/null; kill $vig 2>/dev/null
