#!/bin/bash
# Monta a imagem do pricebuddy a partir de um branch do fork
# supergarotinho/pricebuddy e publica no Docker Hub.
#
# Uso:
#   pricebuddy-image.sh build <branch>   # copia o branch e monta a imagem local
#   pricebuddy-image.sh deploy <branch>  # monta a imagem e publica no Docker Hub
#
# O DOCKER_USERNAME vem do mise (mise.toml, secao [env]) e o DOCKER_PASSWORD do
# fnox (fnox.toml). O login e o push rodam dentro de "fnox exec", que e o
# unico lugar onde o secret existe no ambiente.

PROGNAME="$(basename "$0")"
readonly PROGNAME
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly SCRIPT_DIR
SCRIPT_PATH="${SCRIPT_DIR}/${PROGNAME}"
readonly SCRIPT_PATH

# -e : scripts fails if any command in a pipeline fails (afects subshells). Excluding commands in a if;while; precedding with !; non-final command in a && or || list
# -u : fails if the variable is unset
# -f : Disable filename expansion (globbing)
# -o pipefail: se falhar, retorna o codigo de erro do ultimo comando com erro
set -eufo pipefail

# **********************
#    Configuração
# **********************

# Repositorio (fork) de onde o branch do pricebuddy e copiado.
SOURCE_REPO="${SOURCE_REPO:-https://github.com/supergarotinho/pricebuddy.git}"

# Imagem montada e publicada no Docker Hub.
IMAGE="${IMAGE:-supergarotinho/pricebuddy:latest}"

# Dockerfile do pricebuddy. O contexto de build e a raiz do repo clonado.
DOCKERFILE="${DOCKERFILE:-docker/php.dockerfile}"

# Ferramentas. Podem ser sobrescritas por variaveis de ambiente para que a
# suite de testes rode o script de forma isolada.
GIT_BIN="${GIT_BIN:-git}"
DOCKER_BIN="${DOCKER_BIN:-docker}"
FNOX_BIN="${FNOX_BIN:-fnox}"

# Pasta de trabalho onde o branch e clonado. Fica em /tmp e e apagada no fim.
WORK_DIR=""

cleanup() {
	if [[ -n "${WORK_DIR}" && -d "${WORK_DIR}" ]]; then
		rm -rf "${WORK_DIR}"
	fi
}
trap cleanup EXIT

log() {
	printf '%s: %s\n' "${PROGNAME}" "$*"
}

die() {
	printf '%s: ERRO: %s\n' "${PROGNAME}" "$*" >&2
	exit 1
}

usage() {
	cat <<EOF
Uso: ${PROGNAME} build <branch>
     ${PROGNAME} deploy <branch>

  build  copia o branch do fork e monta a imagem ${IMAGE} localmente
  deploy copia o branch, monta a imagem e publica no Docker Hub

Branches disponiveis em ${SOURCE_REPO}:
EOF
	"${GIT_BIN}" ls-remote --heads "${SOURCE_REPO}" 2>/dev/null |
		awk '{ sub("refs/heads/", "", $2); print "  " $2 }' || true
}

# Confere se o branch tem um formato valido antes de usarlo em comando do git.
validate_branch() {
	local branch="$1"

	if [[ ! "${branch}" =~ ^[A-Za-z0-9][A-Za-z0-9._/-]*$ ]]; then
		die "branch invalido: ${branch}"
	fi
}

# Confere se o branch existe no fork.
branch_exists() {
	local branch="$1"
	local branches

	branches="$("${GIT_BIN}" ls-remote --heads "${SOURCE_REPO}" 2>/dev/null |
		awk '{ sub("refs/heads/", "", $2); print $2 }')" || return 1

	grep -Fxq -- "${branch}" <<<"${branches}"
}

# Copia o branch do fork para uma pasta temporaria.
checkout_branch() {
	local branch="$1"
	local target

	WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/pricebuddy-image.XXXXXX")"
	target="${WORK_DIR}/pricebuddy"

	log "copiando o branch ${branch} de ${SOURCE_REPO}"
	"${GIT_BIN}" clone --quiet --depth 1 --single-branch --branch "${branch}" \
		"${SOURCE_REPO}" "${target}"
}

# Monta a imagem a partir do branch copiado.
build_image() {
	local branch="$1"
	local source_dir="${WORK_DIR}/pricebuddy"

	# O pricebuddy usa o arquivo VERSION para saber qual versao esta rodando.
	# O build oficial do pricebuddy faz o mesmo antes de montar a imagem.
	printf '%s\n' "${branch}" >"${source_dir}/VERSION"

	log "montando ${IMAGE} a partir do branch ${branch}"
	"${DOCKER_BIN}" build \
		--file "${source_dir}/${DOCKERFILE}" \
		--tag "${IMAGE}" \
		--build-arg "APP_VERSION=${branch}" \
		"${source_dir}"
}

# Login no Docker Hub e push da imagem. Roda dentro do "fnox exec", e ai que
# o DOCKER_PASSWORD existe no ambiente.
publish_image() {
	if [[ -z "${DOCKER_USERNAME:-}" ]]; then
		die "DOCKER_USERNAME nao definido (defina em mise.toml, secao [env])"
	fi
	if [[ -z "${DOCKER_PASSWORD:-}" ]]; then
		die "DOCKER_PASSWORD nao disponivel (o fnox nao conseguiu descriptografar o secret)"
	fi

	log "autenticando no Docker Hub como ${DOCKER_USERNAME}"
	printf '%s' "${DOCKER_PASSWORD}" |
		"${DOCKER_BIN}" login --username "${DOCKER_USERNAME}" --password-stdin

	log "publicando ${IMAGE}"
	"${DOCKER_BIN}" push "${IMAGE}"
}

# Chama o proprio script dentro do "fnox exec" para fazer o login e o push.
# O fnox le o fnox.toml da pasta atual, entao o comando roda na raiz do repo.
publish() {
	(cd "${SCRIPT_DIR}" && "${FNOX_BIN}" exec -- "${SCRIPT_PATH}" --publish-image)
}

main() {
	local action="${1:-}"
	local branch="${2:-}"

	# Chamada interna: o script se reexecuta dentro do "fnox exec" para
	# publicar a imagem com o secret no ambiente.
	if [[ "${action}" == "--publish-image" ]]; then
		publish_image
		return 0
	fi

	case "${action}" in
	build | deploy) ;;
	*)
		usage
		die "acao invalida: ${action:-<vazia>}"
		;;
	esac

	if [[ -z "${branch}" ]]; then
		usage
		die "informe o branch que quer usar"
	fi

	validate_branch "${branch}"

	if ! branch_exists "${branch}"; then
		usage
		die "branch ${branch} nao existe em ${SOURCE_REPO}"
	fi

	checkout_branch "${branch}"
	build_image "${branch}"

	if [[ "${action}" == "deploy" ]]; then
		publish
	fi
}

main "$@"
