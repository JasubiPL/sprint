#!/bin/zsh
# Compila el juego para Android. Uso: tools/unity/build.sh [setup|shots|test|apk|dev]
# La llave de firma vive fuera del repo, en ~/.sprint/ (o en SPRINT_KEYS). Se crea sola la primera vez: respáldala.
set -e
root=${0:A:h:h:h}; ver=$(awk '/m_EditorVersion:/{print $2}' $root/unity/ProjectSettings/ProjectVersion.txt); unity=${UNITY:-/Applications/Unity/Hub/Editor/$ver/Unity.app/Contents/MacOS/Unity}; out=$root/_out/unity; mkdir -p $out
[[ -x $unity ]] || { echo "Falta Unity $ver"; exit 1 }
export SPRINT_OUT=${SPRINT_OUT:-$out/shots}
go(){ local log=$out/$1.log; shift; $unity -batchmode -projectPath $root/unity -buildTarget ${target:-StandaloneOSX} -logFile $log "$@" || { grep -E "error CS|Error:|Exception|error:" $log | sort -u | head -30; echo "Falló. Registro: $log"; return 1 } ; grep -E "^SPRINT|^SHOT|Shader error|Shader warning" $log | sort -u -s -k1,9 || true }
keys(){
  local d=${SPRINT_KEYS:-$HOME/.sprint}; mkdir -p $d; chmod 700 $d
  if [[ ! -f $d/release.keystore ]]; then
    local jdk=/Applications/Unity/Hub/Editor/$ver/PlaybackEngines/AndroidPlayer/OpenJDK/bin/keytool; [[ -x $jdk ]] || jdk=keytool
    (umask 077; openssl rand -hex 20 > $d/release.pass)
    $jdk -genkeypair -keystore $d/release.keystore -alias sprint -keyalg RSA -keysize 4096 -validity 10950 -dname "CN=Sprint" -storetype PKCS12 -storepass:file $d/release.pass -keypass:file $d/release.pass >/dev/null 2>&1; chmod 600 $d/release.keystore; echo "Llave nueva en $d. Respáldala: sin ella no hay actualizaciones."
  fi
  export SPRINT_KEYSTORE=$d/release.keystore SPRINT_KEY_ALIAS=sprint; export SPRINT_KEYSTORE_PASS="$(<$d/release.pass)"
}
case ${1:-apk} in
  setup) go setup -quit -executeMethod Build.Setup;;
  shots) go shots -executeMethod Shots.Run;;
  test) $unity -batchmode -projectPath $root/unity -buildTarget StandaloneOSX -runTests -testPlatform EditMode -testResults $out/tests.xml -logFile $out/test.log; grep -oE '<test-run [^>]*' $out/tests.xml | grep -oE '(total|passed|failed)="[0-9]+"';;
  apk) target=Android; keys; export SPRINT_APK=${SPRINT_APK:-$out/sprint.apk}; go apk -quit -executeMethod Build.Android; ls -lh $SPRINT_APK;;
  dev) target=Android; export SPRINT_DEV=1 SPRINT_APK=${SPRINT_APK:-$out/sprint-dev.apk}; go dev -quit -executeMethod Build.Android; ls -lh $SPRINT_APK;;
esac
