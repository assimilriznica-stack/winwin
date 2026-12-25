#!/usr/bin/env bash
set -u

repo="${WINWIN_REPO:-/media/jln/disk2t/Linux/Projekti/WinWin}"
remote="${WINWIN_REMOTE:-https://github.com/assimilriznica-stack/winwin.git}"

die() {
    echo "GREŠKA: $1" >&2
    exit 1
}

command -v git >/dev/null 2>&1 || die "Git nije dostupan."
if [[ ! -e "$repo" ]]; then
    git clone "$remote" "$repo" || die "WinWin repozitorijum nije moguće preuzeti sa GitHuba."
fi
[[ -d "$repo" && -e "$repo/.git" ]] || die "WinWin repozitorijum nije pronađen: $repo"

actual_remote=$(git -C "$repo" remote get-url origin) || die "WinWin repozitorijum nema origin remote."
[[ "$actual_remote" == "$remote" ]] || die "WinWin repozitorijum nema očekivani origin remote."
branch=$(git -C "$repo" symbolic-ref --short HEAD) || die "Nije moguće odrediti aktivnu granu."
[[ "$branch" == "main" ]] || die "Sinhronizacija radi samo na main grani."

git -C "$repo" add -A || die "Git nije mogao da pripremi lokalne izmene."
git -C "$repo" diff --cached --quiet
diff_exit=$?
(( diff_exit <= 1 )) || die "Git nije mogao da proveri lokalne izmene."
if (( diff_exit == 1 )); then
    author=$(git -C "$repo" config user.name)
    email=$(git -C "$repo" config user.email)
    [[ -n "$author" && -n "$email" ]] || die "Git user.name i user.email nisu podešeni."
    git -C "$repo" commit -m "WinWin Linux: $(date '+%Y-%m-%d %H:%M:%S')" || die "Lokalne izmene nisu snimljene."
fi

if ! git -C "$repo" pull --rebase origin main; then
    git -C "$repo" rebase --abort >/dev/null 2>&1 || true
    die "Preuzimanje je prekinuto. Lokalne izmene su sačuvane; proveri vezu ili sukob izmena."
fi
git -C "$repo" push -u origin main || die "Slanje izmena nije uspelo."
head=$(git -C "$repo" rev-parse --short HEAD) || die "Nije moguće pročitati sinhronizovanu verziju."
echo "WinWin je sinhronizovan. Verzija: $head"
