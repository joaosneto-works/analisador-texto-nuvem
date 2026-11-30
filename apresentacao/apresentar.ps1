# Script de apresentação (Windows / PowerShell).
# Não faz build nem deploy: só acorda a aplicação na nuvem e abre os links.
# Jeito fácil de rodar: dar dois cliques em "apresentar.bat" na raiz do projeto.

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

# Lê os links do links.txt que fica na mesma pasta deste script
# (funciona em qualquer PC, não depende de caminho fixo).
$links = @{}
Get-Content -Path (Join-Path $PSScriptRoot 'links.txt') -Encoding UTF8 | ForEach-Object {
    if ($_ -match '^\s*([A-Z_]+)\s*=\s*(.+?)\s*$') { $links[$Matches[1]] = $Matches[2] }
}
$app    = $links['APP_URL'].TrimEnd('/')
$github = $links['GITHUB_URL'].TrimEnd('/')
$raizProjeto = Split-Path $PSScriptRoot -Parent

function Abrir($url) { Write-Host "  abrindo $url"; Start-Process $url }

function Acordar-App {
    # No plano gratuito do Render a app "dorme" depois de 15 min parada.
    # Aqui a gente chama /health até ela responder (pode levar ~1 minuto).
    Write-Host ""
    Write-Host "Acordando a aplicação em $app ..." -ForegroundColor Cyan
    $inicio = Get-Date
    for ($i = 1; $i -le 24; $i++) {
        try {
            $r = Invoke-WebRequest -Uri "$app/health" -UseBasicParsing -TimeoutSec 15
            if ($r.StatusCode -eq 200) {
                $seg = [math]::Round(((Get-Date) - $inicio).TotalSeconds, 1)
                Write-Host "  no ar! respondeu em $seg s" -ForegroundColor Green
                $info = Invoke-RestMethod -Uri "$app/api/info" -TimeoutSec 15
                Write-Host ("  {0} | instância {1} | CPU {2} ({3} vCPU) | RAM {4} de {5} MB" -f `
                    $info.plataforma, $info.instancia, $info.arquitetura, $info.limite_cpu_container, `
                    $info.memoria_processo_mb, $info.limite_memoria_container_mb)
                return
            }
        } catch {
            Write-Host "  tentativa $i ainda sem resposta, esperando..." -ForegroundColor DarkGray
            Start-Sleep -Seconds 5
        }
    }
    Write-Host "  A aplicação não respondeu. Confira o painel do Render." -ForegroundColor Red
}

function Teste-Carga {
    $py = Get-Command python -ErrorAction SilentlyContinue
    if (-not $py) { Write-Host "  Python não encontrado neste PC; pulei o teste de carga." -ForegroundColor Yellow; return }
    $env:PYTHONIOENCODING = 'utf-8'
    & python (Join-Path $raizProjeto 'ferramentas\teste_carga.py') $app 100 3
}

Acordar-App

while ($true) {
    Write-Host ""
    Write-Host "=== Analisador de Texto - Apresentação ARQ II ===" -ForegroundColor Cyan
    Write-Host " 1) Abrir a aplicação na nuvem"
    Write-Host " 2) Abrir o repositório no GitHub"
    Write-Host " 3) Abrir o Dockerfile (GitHub)"
    Write-Host " 4) Abrir o Mapa de Arquitetura (GitHub)"
    Write-Host " 5) Abrir o /api/info (JSON da máquina na nuvem)"
    Write-Host " 6) Rodar teste de carga: 100 usuários simultâneos"
    Write-Host " 7) Abrir tudo (1 a 4)"
    Write-Host " 8) Acordar a aplicação de novo"
    Write-Host " 9) Abrir os SLIDES no PowerPoint"
    if (Test-Path (Join-Path $raizProjeto 'roteiro\README.md')) { Write-Host "10) Abrir o roteiro de falas (só existe no PC do grupo)" }
    Write-Host " 0) Sair"
    $op = Read-Host "Escolha"
    switch ($op) {
        '1' { Abrir $app }
        '2' { Abrir $github }
        '3' { Abrir "$github/blob/main/Dockerfile" }
        '4' { Abrir "$github/blob/main/docs/ARQUITETURA.md" }
        '5' { Abrir "$app/api/info" }
        '6' { Teste-Carga }
        '7' { Abrir $app; Abrir $github; Abrir "$github/blob/main/Dockerfile"; Abrir "$github/blob/main/docs/ARQUITETURA.md" }
        '8' { Acordar-App }
        '9' { $s = Join-Path $raizProjeto 'roteiro\Apresentacao_AEDN2_Analisador_Nuvem.pptx'; if (Test-Path $s) { Abrir $s } else { Write-Host "  slides não encontrados neste PC (ficam no repositório privado)" -ForegroundColor Yellow } }
        '10' { $r = Join-Path $raizProjeto 'roteiro\README.md'; if (Test-Path $r) { Abrir $r } else { Write-Host "  roteiro não encontrado neste PC" -ForegroundColor Yellow } }
        '0' { exit 0 }
        default { Write-Host "  opção inválida" -ForegroundColor Yellow }
    }
}
