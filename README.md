# WinWin

WinWin je ručni dvosmerni Git sinhronizator projekta između Linuxa i Windowsa.
Pokretač snimi lokalne izmene, bezbedno preuzme udaljene (`pull --rebase`) i pošalje
svoje izmene na `main` granu. Pri sukobu se zaustavlja i čuva lokalni rad.

## Pokretanje

- **Linux:** dvoklik na `Sinhronizuj-WinWin-Linux.desktop` ili pokreni
  `Sinhronizuj-WinWin-prikaz.sh` u terminalu.
- **Windows:** dvoklik na `Sinhronizuj-WinWin-Windows.cmd`.

Podrazumevane putanje:

- Linux repo: `/media/jln/disk2t/Linux/Projekti/WinWin`
- Windows repo: `E:\Linux\Projekti\WinWin`
- Remote: `https://github.com/assimilriznica-stack/winwin.git`

Putanje se mogu promeniti kroz `WINWIN_REPO` i `WINWIN_REMOTE` (Linux) odnosno
`-RepoPath` i `-RemoteUrl` (Windows).

## Ikone

Pripremljene ikone su u `assets/icons`:

- Linux launcher koristi `assets/icons/linux/hicolor/512x512/apps/winwin.png`.
- Windows prečica koristi `assets/icons/windows/winwin-icon.ico`.
- Android resursi su u `assets/icons/android/`.

## Testovi

```bash
python3 -m unittest tests/test_winwin_sync.py -v
```

Windows testovi se preskaču na Linuxu, a Linux testovi na Windowsu.
