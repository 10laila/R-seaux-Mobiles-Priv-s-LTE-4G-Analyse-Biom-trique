# À sourcer : charge config/parametres.env sans écraser les variables déjà définies.
_cfg="$(dirname "${BASH_SOURCE[0]}")/../config/parametres.env"
while IFS='=' read -r _k _v; do
    [[ $_k =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]] || continue
    _v=${_v%\"}; _v=${_v#\"}
    [ -n "${!_k+x}" ] || printf -v "$_k" '%s' "$_v"
done < "$_cfg"
unset _cfg _k _v
