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
  source='https://raw.githubusercontent.com/dkaraush/tinyasr/5144cc9dc6251fc6f451d59f3431e1664ab07fc3/models'
  bundle="$root/tinyasr-en-fa-v1"
  verify_tinyasr() (
    cd "$1"
    sha256sum -c <<'EOF'
026ec5da9f9eede7619f2c18e1fe2766a389dd6368f998572d2edc7cb9e36411  en-fa.tzf.gz
4f4fd094f7d05a852d037c5c190c91fd2c0b87047f4f788da63ad7322e7fbc13  silero_vad.onnx.gz
EOF
  )
  if [ -d "$bundle" ] && verify_tinyasr "$bundle"; then
    :
  else
    if [ -d "$bundle" ]; then
      echo "tinyasr-en-fa-v1 failed verification; moving it aside and downloading it again" >&2
      mv "$bundle" "$bundle.corrupt.$$"
    fi
    stage=$(mktemp -d "$root/.tinyasr.XXXXXX")
    trap 'rm -f "$stage/en-fa.tzf.gz" "$stage/silero_vad.onnx.gz"; rmdir "$stage" 2>/dev/null || :' EXIT
    trap 'exit 1' HUP INT TERM
    curl --fail --proto '=https' --retry 5 --connect-timeout 30 --max-time 1800 \
      --max-filesize 30111631 --output "$stage/en-fa.tzf.gz" "$source/en-fa.tzf.gz"
    curl --fail --proto '=https' --retry 5 --connect-timeout 30 --max-time 1800 \
      --max-filesize 1936861 --output "$stage/silero_vad.onnx.gz" "$source/silero_vad.onnx.gz"
    verify_tinyasr "$stage"
    chmod 644 "$stage/en-fa.tzf.gz" "$stage/silero_vad.onnx.gz"
    chmod 755 "$stage"
    # The container uses BusyBox mv; -T prevents nesting under an existing bundle.
    mv -T "$stage" "$bundle"
  fi
fi
