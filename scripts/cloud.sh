#!/usr/bin/env bash
# Usage: scripts/cloud.sh image | preview | up | down
# "up" creates paid resources, so ask Manisha first. "down" deletes everything except the budget alert.
set -euo pipefail
cd "$(dirname "$0")/.."
GROUP=approach-review-demo
APP=approach-review-demo # the unique name of the sign in record in Entra ID
BUILD=data/cloud_build

image() { # build for the processor type that Azure runs
  export DYLD_LIBRARY_PATH="$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs"
  .venv/bin/python -m approach_review.cloud bundle
  rm -rf "$BUILD" && mkdir -p "$BUILD/data" "$BUILD/src/approach_review"
  uv pip install -q --target "$BUILD/deps" --python-version 3.12 --python-platform x86_64-manylinux_2_28 \
    --only-binary :all: --require-hashes -r infra/requirements.txt
  for f in __init__ audit checker cloud desk detector evidence; do cp "src/approach_review/$f.py" "$BUILD/src/approach_review/"; done
  cp src/approach_review/desk.html "$BUILD/src/approach_review/"
  cp -R data/cloud "$BUILD/data/cloud"
  chmod -R a+rX "$BUILD" # the container does not run as the owner of these files
  docker build --platform linux/amd64 -t approach-review-page -f infra/Dockerfile "$BUILD"
}

deploy() { # $1 is create or what-if, $2 is the image tag
  az deployment sub "$1" --name approach-review --location eastus2 --template-file infra/main.bicep \
    --parameters "reviewerId=$(az ad signed-in-user show --query id -o tsv)" "image=$2" "${@:3}"
}

launch() { # keep the page off the internet until the sign in is in place, then test it with an invented name
  deploy create "$1" "open=false" -o none
  sleep 60
  url=$(deploy create "$1" "open=true" --query properties.outputs.url.value -o tsv)
  for _ in 1 2 3 4 5 6; do
    code=$(curl -s -m 60 -o /dev/null -w "%{http_code}" -H "X-MS-CLIENT-PRINCIPAL-NAME: invented" "$url/api/queue" || true)
    echo "A request with an invented name got $code"
    if [[ $code == 200 ]]; then
      az containerapp ingress disable --resource-group "$GROUP" --name approach-review -o none
      echo "The sign in does not work. The page is offline."; exit 1
    fi
    sleep 5
  done
  echo "$url"
}

case "${1:-}" in
  image) image ;;
  preview) deploy what-if page:preview --result-format ResourceIdOnly ;;
  up)
    [[ $(az consumption budget list --query "[?name=='approach-review-monthly'] | length(@)" -o tsv) == 1 ]] ||
      { echo "Create the budget alert first."; exit 1; }
    image
    registry=$(deploy create "" --query properties.outputs.registry.value -o tsv)
    tag="page:$(date -u +%Y%m%d%H%M%S)"
    az acr login --name "${registry%%.*}"
    docker tag approach-review-page "$registry/$tag"
    docker push "$registry/$tag"
    launch "$tag" ;;
  launch) launch "$2" ;; # start an image that is already in the registry
  down)
    az monitor log-analytics workspace delete --resource-group "$GROUP" --workspace-name approach-review-logs --force --yes || true
    if [[ $(az group exists --name "$GROUP") == true ]]; then az group delete --name "$GROUP" --yes; fi
    for id in $(az ad app list --filter "uniqueName eq '$APP'" --query "[].id" -o tsv); do az ad app delete --id "$id"; done
    echo "Resource group still there: $(az group exists --name "$GROUP")"
    echo "Resources left in the subscription: $(az resource list --query "length(@)" -o tsv)"
    echo "Sign in records left: $(az ad app list --filter "uniqueName eq '$APP'" --query "length(@)" -o tsv)" ;;
  *) sed -n 2,3p "$0"; exit 1 ;;
esac
