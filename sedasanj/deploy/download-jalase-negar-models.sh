#!/bin/sh
# Download each published model once; incomplete transfers are never published.
set -eu
root=${MODEL_DOWNLOAD_DIR:-/models}/v1
download() {
  destination="$root/$1/$2"
  url=$3
  if [ -s "$destination" ]; then return; fi
  mkdir -p "$(dirname "$destination")"
  temp="$destination.tmp"
  rm -f "$temp"
  trap 'rm -f "$temp"' EXIT HUP INT TERM
  curl --fail --location --retry 5 --retry-delay 5 --connect-timeout 30 --output "$temp" "$url"
  test -s "$temp"
  chmod 644 "$temp"
  mv -f "$temp" "$destination"
  trap - EXIT HUP INT TERM
}
download 'silero-vad' 'silero_vad.onnx' 'https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/silero_vad.onnx'
download 'gtcrn-denoiser' 'gtcrn_simple.onnx' 'https://github.com/k2-fsa/sherpa-onnx/releases/download/speech-enhancement-models/gtcrn_simple.onnx'
download 'campplus-sv-zh-en-16k' 'speaker_embedding.onnx' 'https://github.com/k2-fsa/sherpa-onnx/releases/download/speaker-recongition-models/3dspeaker_speech_campplus_sv_zh_en_16k-common_advanced.onnx'
download 'pyannote-segmentation-3-0' 'model.int8.onnx' 'https://huggingface.co/csukuangfj/sherpa-onnx-pyannote-segmentation-3-0/resolve/main/model.int8.onnx'
download 'ced-tiny-audio-tagging-2024-04-19' 'model.int8.onnx' 'https://huggingface.co/k2-fsa/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19/resolve/main/model.int8.onnx?download=true'
download 'ced-tiny-audio-tagging-2024-04-19' 'class_labels_indices.csv' 'https://huggingface.co/k2-fsa/sherpa-onnx-ced-tiny-audio-tagging-2024-04-19/resolve/main/class_labels_indices.csv?download=true'
download 'shenava-koochik-v1-5-rnnt' 'encoder.int8.onnx' 'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/encoder.int8.onnx?download=true'
download 'shenava-koochik-v1-5-rnnt' 'decoder.int8.onnx' 'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/decoder.int8.onnx?download=true'
download 'shenava-koochik-v1-5-rnnt' 'joiner.int8.onnx' 'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/joiner.int8.onnx?download=true'
download 'shenava-koochik-v1-5-rnnt' 'tokens.txt' 'https://huggingface.co/Reza2kn/Shenava-Koochik-v1.5-RNNT-sherpa-onnx/resolve/main/tokens.txt?download=true'

if [ "${JALASE_NEGAR_PROVISION_TINYASR:-0}" = 1 ]; then
  tinyasr_source='https://raw.githubusercontent.com/dkaraush/tinyasr/5144cc9dc6251fc6f451d59f3431e1664ab07fc3/models'
  tinyasr_vad_sha='4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13'
  tinyasr_vad_size=1936861
  verify_tinyasr() (
    cd "$1"
    printf '%s  %s\n%s  silero_vad.onnx.gz\n' "$3" "$2" "$tinyasr_vad_sha" | sha256sum -c -
  )
  # id, pack file base name, compressed size, SHA-256. The app's catalog
  # (jalase-negar/lib/core/models/model_catalog.dart) holds the same pins.
  provision_tinyasr() {
    id=$1 pack=$2 size=$3 sha=$4
    bundle="$root/$id"
    if [ -d "$bundle" ] && verify_tinyasr "$bundle" "$pack.tzf.gz" "$sha"; then
      return 0
    fi
    if [ -d "$bundle" ]; then
      echo "$id failed verification; moving it aside and downloading it again" >&2
      mv "$bundle" "$bundle.corrupt.$$"
    fi
    stage=$(mktemp -d "$root/.tinyasr.XXXXXX")
    trap 'rm -f "$stage/$pack.tzf.gz" "$stage/silero_vad.onnx.gz"; rmdir "$stage" 2>/dev/null || :' EXIT
    trap 'exit 1' HUP INT TERM
    curl --fail --proto '=https' --retry 5 --connect-timeout 30 --max-time 1800 \
      --max-filesize "$size" --output "$stage/$pack.tzf.gz" "$tinyasr_source/$pack.tzf.gz"
    curl --fail --proto '=https' --retry 5 --connect-timeout 30 --max-time 1800 \
      --max-filesize "$tinyasr_vad_size" --output "$stage/silero_vad.onnx.gz" "$tinyasr_source/silero_vad.onnx.gz"
    verify_tinyasr "$stage" "$pack.tzf.gz" "$sha"
    chmod 644 "$stage/$pack.tzf.gz" "$stage/silero_vad.onnx.gz"
    chmod 755 "$stage"
    # The container uses BusyBox mv; -T prevents nesting under an existing bundle.
    mv -T "$stage" "$bundle"
    trap - EXIT HUP INT TERM
  }
  provision_tinyasr tinyasr-en-fa-v1 en-fa 30111631 '026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411'
  provision_tinyasr tinyasr-ar-v1 ar 31288207 '5fe1ead077de58c3ad899b9ca8f25bf64797872ca8f8a380d41a8ed927e8cbb4'
  provision_tinyasr tinyasr-tr-az-v1 tr-az 31313514 '84120b4649fa4d0d44888ef149d03cac9e4cdfd895d3dd17739f07cc63c85f67'
  provision_tinyasr tinyasr-en-ru-uk-v1 en-ru-uk 33400935 '5215d4e6c90b9c119f1267862d83833ba5b6ea9c28c5df4ebefe4265e26f2f53'
  provision_tinyasr tinyasr-uz-v1 uz 34192850 '525696fb30a35ca5adb5615faec55553f451b9c2aa5401b33fa15bec2ae833b6'
  provision_tinyasr tinyasr-fr-de-v1 fr-de 32274593 'bad824503ae2250abab9004e36e863746e540209e01200a2294314e185a6b226'
  provision_tinyasr tinyasr-en-es-it-pt-v1 en-es-it-pt 32201841 '7f2dcfcf16abd076769291aff538afa48ae08697c1ec69b90c7b9896f28b2e20'
  provision_tinyasr tinyasr-hi-mr-ur-v1 hi-mr-ur 31845599 '5f537351717b1770462a9d5b5c073e02a8f861b7610afcf517f7b7127cff3840'
  provision_tinyasr tinyasr-id-ms-v1 id-ms 31307751 '6182c427226c7ac59e92690fb86cde8414eba8ecb41af1d048bfb19d0e552756'
  provision_tinyasr tinyasr-zh-v1 zh 37248441 '5c381dab6ed388ac485c957835e3fe0d67edaebf00c98163b0666dabab478eea'
  provision_tinyasr tinyasr-en-km-v1 en-km 30127841 '3c967ecf85208ef859f8610084df306b844f01a82f072aeda1413f960774d590'
fi
