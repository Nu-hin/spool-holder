#!/bin/bash
# Usage: render.sh export            export meshes from the saved model
#        render.sh SHOT [options]    render one shot (names: SHOTS in scene.py; options: top of scene.py)
#        render.sh all [options]     export, then render every shot
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

# Both programs can exit with 0 after a script error, so look for the success line
run() {
    local ok=$1 log
    shift
    log=$("$@" </dev/null 2>&1) || true
    grep -q "$ok" <<<"$log" || { echo "$log" >&2; exit 1; }
    grep "$ok" <<<"$log"
}
export_meshes() {
    run "EXPORT OK" flatpak run --env=MODEL="$PWD/../spool-holder.FCStd" --env=OUT="$PWD/meshes" \
        --command=FreeCADCmd org.freecad.FreeCAD "$PWD/export.py"
}
render() {
    run "RENDER OK" flatpak run org.blender.Blender --background --factory-startup \
        --python-exit-code 1 --python "$PWD/scene.py" -- --shot "$@"
}

case ${1:?see usage in the script} in
    export) export_meshes ;;
    all) shift; export_meshes; for s in 3030 3030-spool 2020 2020-spool exploded print; do render "$s" "$@"; done ;;
    *) render "$@" ;;
esac
