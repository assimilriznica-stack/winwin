param(
    [string]$RepoPath = 'E:\Linux\Projekti\WinWin',
    [string]$RemoteUrl = 'https://github.com/assimilriznica-stack/winwin.git'
)

$ErrorActionPreference = 'Stop'

function Invoke-Git {
    param([Parameter(ValueFromRemainingArguments = $true)][string[]]$GitArgs)
    & git -C $RepoPath @GitArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Git nije uspeo: git $($GitArgs -join ' ')"
    }
}

try {
    if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
        throw 'Git nije dostupan.'
    }
    if (-not (Test-Path -LiteralPath $RepoPath)) {
        & git clone $RemoteUrl $RepoPath
        if ($LASTEXITCODE -ne 0) {
            throw 'WinWin repozitorijum nije moguće preuzeti sa GitHuba.'
        }
    }
    if (-not (Test-Path -LiteralPath (Join-Path $RepoPath '.git'))) {
        throw "WinWin repozitorijum nije pronađen: $RepoPath"
    }

    $actualRemote = (& git -C $RepoPath remote get-url origin).Trim()
    if ($LASTEXITCODE -ne 0 -or $actualRemote -ne $RemoteUrl) {
        throw 'WinWin repozitorijum nema očekivani origin remote.'
    }
    $branch = (& git -C $RepoPath symbolic-ref --short HEAD).Trim()
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') {
        throw 'Sinhronizacija radi samo na main grani.'
    }

    Invoke-Git add -A
    & git -C $RepoPath diff --cached --quiet
    $diffExit = $LASTEXITCODE
    if ($diffExit -gt 1) {
        throw 'Git nije mogao da proveri lokalne izmene.'
    }
    if ($diffExit -eq 1) {
        $author = (& git -C $RepoPath config user.name).Trim()
        $email = (& git -C $RepoPath config user.email).Trim()
        if (-not $author -or -not $email) {
            throw 'Git user.name i user.email nisu podešeni.'
        }
        Invoke-Git commit -m "WinWin Windows: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
    }

    & git -C $RepoPath pull --rebase origin main
    if ($LASTEXITCODE -ne 0) {
        & git -C $RepoPath rebase --abort 2>$null
        throw 'Preuzimanje je prekinuto. Lokalne izmene su sačuvane; proveri vezu ili sukob izmena.'
    }
    Invoke-Git push -u origin main
    $head = (& git -C $RepoPath rev-parse --short HEAD).Trim()
    Write-Host "WinWin je sinhronizovan. Verzija: $head" -ForegroundColor Green
    exit 0
}
catch {
    Write-Host "GREŠKA: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
