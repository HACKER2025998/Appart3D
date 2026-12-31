#!/usr/bin/env bash
# Lance tout Appart 3D sur Linux ou macOS : ./start.sh
#   ./start.sh          construit et démarre, puis ouvre le site
#   ./start.sh stop     arrête (les comptes et réservations sont conservés)
#   ./start.sh logs     affiche les journaux en direct
#   ./start.sh test     lance les tests de l'API
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
say() { printf '\033[1;36m%s\033[0m\n' "$*"; }
die() { printf '\033[1;31m%s\033[0m\n' "$*" >&2; exit 1; }

# 1. Vérifier Docker
command -v docker >/dev/null || die "Docker est introuvable. Installez-le : https://docs.docker.com/get-docker/"
docker compose version >/dev/null 2>&1 || die "Il manque Docker Compose v2 (commande « docker compose »)."
docker info >/dev/null 2>&1 || die "Docker ne répond pas. Démarrez-le (Linux : sudo systemctl start docker) et vérifiez que votre utilisateur est dans le groupe docker."

case "${1:-start}" in
  start) ;;
  stop) docker compose down; exit ;;
  logs) exec docker compose logs -f --tail=100 ;;
  test) docker compose build -q api; exec docker compose run --rm --no-deps -v "$PWD/backend/tests:/app/tests:ro" api sh -c "pip install -q --root-user-action=ignore httpx && python -m unittest discover -s tests" ;;
  *) die "Usage : ./start.sh [start|stop|logs|test]" ;;
esac

# 2. Créer .env au premier lancement, avec une clé propre à ce poste
if [[ ! -f .env ]]; then
  secret=$(head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n')
  (umask 077; sed "s/^OTP_HASH_SECRET=.*/OTP_HASH_SECRET=$secret/" .env.example > .env)
  say "Fichier .env créé."
fi

# 3. Construire et démarrer ; --wait attend que l'API et le back-office répondent
say "Construction et démarrage (quelques minutes la première fois)..."
docker compose up --build -d --wait --wait-timeout 120 --remove-orphans || { docker compose logs --tail=60; die "Le démarrage a échoué. Le port 5173, 8000 ou 8001 est peut-être déjà pris."; }

# 4. Attendre le site
for _ in $(seq 1 60); do
  if docker compose exec -T web wget -qO /dev/null http://127.0.0.1:5173/api/health 2>/dev/null; then ready=1; break; fi
  sleep 1
done
[[ ${ready:-} ]] || { docker compose logs --tail=60; die "Le site ne répond pas. Les journaux ci-dessus indiquent pourquoi."; }

say "Appart 3D est prêt : http://localhost:5173"
ip=$( (hostname -I 2>/dev/null || true) | awk '{print $1}')
[[ $ip ]] && echo "  Téléphone ou tablette (même Wi-Fi) : http://$ip:5173"
echo "  Documentation de l'API             : http://localhost:8000/docs"
echo "  Back-office Django                 : bouton en bas du menu Administration"
grep -q '^SMTP_HOST=.\+' .env || echo "  Sans SMTP dans .env, le code de connexion s'affiche à l'écran."
echo "  Arrêter : ./start.sh stop"
[[ ${NO_BROWSER:-} ]] || { (xdg-open http://localhost:5173 || open http://localhost:5173) >/dev/null 2>&1 & } || true
