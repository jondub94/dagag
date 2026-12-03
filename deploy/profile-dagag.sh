# D.A.G.A.G.: gör att `dagag ...` fungerar direkt för den inloggade användaren.
# Installeras som /etc/profile.d/dagag.sh (root:root, 0644). Läses bara av interaktiva skal; `sudo -u dagag dagag ...`
# och skript påverkas inte. sudo frågar efter lösenordet en gång per sudo-timeout.
case $- in
    *i*)
        if [ -x /opt/dagag/venv/bin/dagag ] && [ "$(id -un)" != "dagag" ]; then
            # shellcheck disable=SC2032,SC2033  # sudo startar binären, inte funktionen
            dagag() { (cd /tmp && sudo -u dagag /opt/dagag/venv/bin/dagag "$@"); }
        fi
        ;;
esac
