#!/usr/bin/env bash
# Local CI for ai-cloud-operations-hub. The pre-push gate, the Mac runner and
# the public copy's ci.yml all run this script.
#   bash ci/run.sh --fast   check (install, typecheck, lint, test, build, ...)
#   bash ci/run.sh          adds services (Docker Compose smoke test; needs Docker)
# STAGES=a,b limits the run to those stages.
set -euo pipefail
# shellcheck source=/dev/null
. "$(dirname "$0")/lib.sh"
ci_init "$@"

# check-project.sh takes the project folder relative to the git root: in the
# monorepo that is "ai-cloud-operations-hub", in the public copy it is ".".
check() {
  local project
  project=$(git rev-parse --show-prefix)
  project=${project%/}
  bash .github/scripts/check-project.sh "${project:-.}"
}

# smoke.sh already brings compose down in its own EXIT trap; this one also
# covers the script being killed before that trap is set.
services() {
  trap 'docker compose --profile monitoring down -v >/dev/null 2>&1 || true' EXIT
  bash .github/scripts/smoke.sh
}

ci_stage check check
ci_docker_stage services services
ci_finish
