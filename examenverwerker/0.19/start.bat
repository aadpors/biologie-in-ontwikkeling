@echo off
REM Portable Windows-startprocedure voor Examenverwerker.
setlocal
REM ================================================================
REM Examenverwerker starten op Windows
REM
REM De lokale OCR-engine gebruikt ONNX Runtime. Daarvoor gebruiken we
REM bewust Python 3.12: die versie heeft beschikbare Windows-wheels voor
REM alle benodigde OCR-afhankelijkheden. Een willekeurige nieuwere Python
REM (bijvoorbeeld een preview/nieuwe hoofdversie) kan pip anders laten
REM mislukken met "No matching distribution found".
REM
REM De virtuele omgeving staat uitsluitend in deze projectmap. Als daarin
REM eerder een incompatibele Python-versie is gebruikt, wordt alleen die
REM wegwerpomgeving opnieuw aangemaakt; examendata blijft onaangeroerd.
REM ================================================================

REM Zorg dat alle relatieve paden naar deze map verwijzen, ook wanneer
REM de gebruiker het .bat-bestand via een snelkoppeling start.
cd /d "%~dp0"

set "PYTHON_EXE=.venv\Scripts\python.exe"

REM Gebruik de Windows Python Launcher om exact Python 3.12 te kiezen.
REM Zo hangt de applicatie niet af van de eerste "python" op de PATH.
where py >nul 2>nul
if errorlevel 1 (
    echo.
    echo FOUT: De Windows Python Launcher ^(py^) is niet gevonden.
    echo Installeer Python 3.12 vanaf https://www.python.org/downloads/
    echo en vink tijdens de installatie 'Python Launcher' aan.
    echo Start daarna start.bat opnieuw.
    echo.
    pause
    exit /b 1
)

py -3.12 --version >nul 2>nul
if errorlevel 1 (
    echo Python 3.12 is nog niet geinstalleerd. Installatie starten...
    REM Moderne versies van de Python Launcher gebruiken de opdracht
    REM "py install" om een runtime te downloaden en te registreren.
    py install 3.12
    if errorlevel 1 (
        echo.
        echo FOUT: Python 3.12 kon niet automatisch worden geinstalleerd.
        echo Voer handmatig "py install 3.12" uit in een terminal.
        echo Controleer daarna met "py -3.12 --version".
        echo.
        pause
        exit /b 1
    )
)

REM Controleer opnieuw: een geslaagde installer-exitcode is niet voldoende
REM als de runtime niet door de launcher geregistreerd is.
py -3.12 --version >nul 2>nul
if errorlevel 1 (
    echo.
    echo FOUT: Python 3.12 is na installatie niet beschikbaar via de launcher.
    echo Voer "py install 3.12" handmatig uit en start opnieuw.
    echo.
    pause
    exit /b 1
)

REM Haal vóór iedere updatecontrole de actuele updater van de publieke main-branch.
REM In CI kan EXAMENVERWERKER_UPDATE_BRANCH tijdelijk naar de kandidaatbranch wijzen.
REM Dit is ook nodig bij bestaande installaties met een oude auto_update.py:
REM een oude updater kan anders nog naar een verouderde releasebranch wijzen.
REM Download eerst naar een tijdelijk bestand; bij netwerkfout blijft de huidige
REM applicatie ongemoeid en wordt de oude updater niet uitgevoerd.
if not "%EXAMENVERWERKER_SKIP_AUTO_UPDATE%"=="1" (
    echo Actuele updatevoorziening ophalen...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $branch=$env:EXAMENVERWERKER_UPDATE_BRANCH; if ([string]::IsNullOrWhiteSpace($branch)) { $branch='main' }; if ($branch.Length -lt 1 -or $branch.Length -gt 120 -or $branch -match '[^A-Za-z0-9._/-]' -or $branch.StartsWith('/')) { throw 'Ongeldige updatebranch.' }; $u='https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/' + $branch + '/examenverwerker/0.19/examenverwerker/auto_update.py'; $t='examenverwerker\auto_update.bootstrap.tmp'; try { Invoke-WebRequest -Uri $u -OutFile $t -TimeoutSec 20 -UseBasicParsing; Move-Item -LiteralPath $t -Destination 'examenverwerker\auto_update.py' -Force; exit 0 } catch { Remove-Item -LiteralPath $t -Force -ErrorAction SilentlyContinue; Write-Host ('Updatevoorziening niet opgehaald: ' + $_.Exception.Message); exit 1 }"
    if not errorlevel 1 (
        echo Controleren op programmupdates...
        if exist "%PYTHON_EXE%" (
            "%PYTHON_EXE%" "examenverwerker\auto_update.py"
        ) else (
            py -3.12 "examenverwerker\auto_update.py"
        )
    ) else (
        echo Automatische update overgeslagen; de bestaande programmaversie blijft behouden.
    )
)

REM Controleer een bestaande omgeving op de juiste Python-hoofd- en
REM subversie. Alleen .venv wordt verwijderd; imports, examens en database
REM staan buiten deze map en blijven dus behouden.
if exist "%PYTHON_EXE%" (
    "%PYTHON_EXE%" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
    if errorlevel 1 (
        echo Bestaande Python-omgeving is niet compatibel. Omgeving opnieuw aanmaken...
        rmdir /s /q .venv
    )
)

REM Maak de virtuele omgeving altijd expliciet met Python 3.12.
if not exist "%PYTHON_EXE%" (
    echo Python 3.12-omgeving aanmaken...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo.
        echo FOUT: De Python 3.12-omgeving kon niet worden aangemaakt.
        pause
        exit /b 1
    )
)

REM Controleer of de omgeving daadwerkelijk met Python 3.12 is aangemaakt.
if not exist "%PYTHON_EXE%" (
    echo.
    echo FOUT: Python 3.12 kon niet correct worden geinitialiseerd.
    pause
    exit /b 1
)

REM Installeer of actualiseer de afhankelijkheden in de lokale omgeving.
REM Door de interpreter hierboven vast te leggen, kan pip een passende
REM ONNX Runtime-wheel voor Windows installeren.
echo Benodigde onderdelen controleren en installeren...
REM Eerst pip herstellen vanuit de standaard Python-bootstrapper. Sommige Windows-
REM installaties leveren een onvolledige pip-package in de venv, waardoor
REM "python -m pip" niet start (pip.__main__ ontbreekt).
"%PYTHON_EXE%" -m ensurepip --upgrade
if errorlevel 1 (
    echo.
    echo FOUT: pip kon vanuit Python niet worden hersteld.
    echo De lokale omgeving wordt verwijderd zodat deze opnieuw kan worden aangemaakt.
    rmdir /s /q .venv
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo FOUT: Python-omgeving opnieuw aanmaken is mislukt.
        pause
        exit /b 1
    )
    set "PYTHON_EXE=.venv\Scripts\python.exe"
    "%PYTHON_EXE%" -m ensurepip --upgrade
    if errorlevel 1 (
        echo FOUT: pip kon ook na opnieuw aanmaken niet worden hersteld.
        pause
        exit /b 1
    )
)
REM Controleer eerst of pip als module echt uitvoerbaar is. Een venv kan
REM pip-metadata bevatten terwijl pip.__main__ ontbreekt of beschadigd is.
"%PYTHON_EXE%" -m pip --version >nul 2>nul
if errorlevel 1 (
    echo pip in de lokale omgeving is beschadigd. Omgeving opnieuw aanmaken...
    rmdir /s /q .venv
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo FOUT: Python-omgeving opnieuw aanmaken is mislukt.
        pause
        exit /b 1
    )
    set "PYTHON_EXE=.venv\Scripts\python.exe"
    "%PYTHON_EXE%" -m ensurepip --upgrade
    if errorlevel 1 (
        echo FOUT: pip kon na opnieuw aanmaken niet worden geinitialiseerd.
        pause
        exit /b 1
    )
    "%PYTHON_EXE%" -m pip --version >nul 2>nul
    if errorlevel 1 (
        echo FOUT: pip werkt ook in de nieuwe omgeving niet.
        pause
        exit /b 1
    )
)
"%PYTHON_EXE%" -m pip install --upgrade pip
if errorlevel 1 (
    echo.
    echo FOUT: pip kon niet worden bijgewerkt.
    pause
    exit /b 1
)
"%PYTHON_EXE%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo FOUT: De benodigde onderdelen konden niet worden geinstalleerd.
    echo Controleer de internetverbinding en probeer het opnieuw.
    pause
    exit /b 1
)

REM Curriculumrubricering wordt na publicatie buiten deze lokale werkruimte uitgevoerd.
REM Daarom installeert of start de normale applicatiestarter geen Ollama-model.

REM Kies een vrije lokale poort. Een oudere Examenverwerker kan nog draaien
REM op poort 8000; die mag niet worden aangezien voor deze nieuwe versie.
REM We laten bestaande processen bewust ongemoeid en starten op 8001, 8002,
REM enzovoort. Zo wordt nooit onbedoeld een oude server geopend of afgesloten.
set "APP_PORT="
for /f %%P in ('powershell -NoProfile -Command "$p=8000; while($p -le 8010){try{$l=[System.Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$p);$l.Start();$l.Stop();Write-Output $p;exit 0}catch{$p++}};exit 1"') do set "APP_PORT=%%P"
if not defined APP_PORT (
    echo.
    echo FOUT: Geen vrije poort gevonden tussen 8000 en 8010.
    echo Sluit een oude lokale Examenverwerker of kies een andere poort.
    pause
    exit /b 1
)

REM De launcher opent de browser pas nadat Uvicorn en de applicatie gereed zijn.
REM Hij sluit de server automatisch wanneer het laatste browsertabblad sluit.
echo.
echo Examenverwerker wordt geinitialiseerd op http://127.0.0.1:%APP_PORT%
echo De webpagina opent zodra de server gereed is.
echo De console sluit automatisch wanneer het laatste browsertabblad wordt gesloten.
echo Ctrl+C blijft beschikbaar als noodstop.
echo.
"%PYTHON_EXE%" -m examenverwerker.launcher --host 127.0.0.1 --port %APP_PORT%

REM Alleen bij een fout blijft de melding zichtbaar; normale afsluiting sluit dit venster.
if errorlevel 1 (
    echo.
    echo De Examenverwerker is met een fout gestopt.
    pause
)
endlocal
 -or $branch.StartsWith('/')) { throw 'Ongeldige updatebranch.' }; $u='https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/' + $branch + '/examenverwerker/0.19/examenverwerker/auto_update.py'; $t='examenverwerker\auto_update.bootstrap.tmp'; try { Invoke-WebRequest -Uri $u -OutFile $t -TimeoutSec 20 -UseBasicParsing; Move-Item -LiteralPath $t -Destination 'examenverwerker\auto_update.py' -Force; exit 0 } catch { Remove-Item -LiteralPath $t -Force -ErrorAction SilentlyContinue; Write-Host ('Updatevoorziening niet opgehaald: ' + $_.Exception.Message); exit 1 }"
    if not errorlevel 1 (
        echo Controleren op programmupdates...
        if exist "%PYTHON_EXE%" (
            "%PYTHON_EXE%" "examenverwerker\auto_update.py"
        ) else (
            py -3.12 "examenverwerker\auto_update.py"
        )
    ) else (
        echo Automatische update overgeslagen; de bestaande programmaversie blijft behouden.
    )
)

REM Controleer een bestaande omgeving op de juiste Python-hoofd- en
REM subversie. Alleen .venv wordt verwijderd; imports, examens en database
REM staan buiten deze map en blijven dus behouden.
if exist "%PYTHON_EXE%" (
    "%PYTHON_EXE%" -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul
    if errorlevel 1 (
        echo Bestaande Python-omgeving is niet compatibel. Omgeving opnieuw aanmaken...
        rmdir /s /q .venv
    )
)

REM Maak de virtuele omgeving altijd expliciet met Python 3.12.
if not exist "%PYTHON_EXE%" (
    echo Python 3.12-omgeving aanmaken...
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo.
        echo FOUT: De Python 3.12-omgeving kon niet worden aangemaakt.
        pause
        exit /b 1
    )
)

REM Controleer of de omgeving daadwerkelijk met Python 3.12 is aangemaakt.
if not exist "%PYTHON_EXE%" (
    echo.
    echo FOUT: Python 3.12 kon niet correct worden geinitialiseerd.
    pause
    exit /b 1
)

REM Installeer of actualiseer de afhankelijkheden in de lokale omgeving.
REM Door de interpreter hierboven vast te leggen, kan pip een passende
REM ONNX Runtime-wheel voor Windows installeren.
echo Benodigde onderdelen controleren en installeren...
REM Eerst pip herstellen vanuit de standaard Python-bootstrapper. Sommige Windows-
REM installaties leveren een onvolledige pip-package in de venv, waardoor
REM "python -m pip" niet start (pip.__main__ ontbreekt).
"%PYTHON_EXE%" -m ensurepip --upgrade
if errorlevel 1 (
    echo.
    echo FOUT: pip kon vanuit Python niet worden hersteld.
    echo De lokale omgeving wordt verwijderd zodat deze opnieuw kan worden aangemaakt.
    rmdir /s /q .venv
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo FOUT: Python-omgeving opnieuw aanmaken is mislukt.
        pause
        exit /b 1
    )
    set "PYTHON_EXE=.venv\Scripts\python.exe"
    "%PYTHON_EXE%" -m ensurepip --upgrade
    if errorlevel 1 (
        echo FOUT: pip kon ook na opnieuw aanmaken niet worden hersteld.
        pause
        exit /b 1
    )
)
REM Controleer eerst of pip als module echt uitvoerbaar is. Een venv kan
REM pip-metadata bevatten terwijl pip.__main__ ontbreekt of beschadigd is.
"%PYTHON_EXE%" -m pip --version >nul 2>nul
if errorlevel 1 (
    echo pip in de lokale omgeving is beschadigd. Omgeving opnieuw aanmaken...
    rmdir /s /q .venv
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo FOUT: Python-omgeving opnieuw aanmaken is mislukt.
        pause
        exit /b 1
    )
    set "PYTHON_EXE=.venv\Scripts\python.exe"
    "%PYTHON_EXE%" -m ensurepip --upgrade
    if errorlevel 1 (
        echo FOUT: pip kon na opnieuw aanmaken niet worden geinitialiseerd.
        pause
        exit /b 1
    )
    "%PYTHON_EXE%" -m pip --version >nul 2>nul
    if errorlevel 1 (
        echo FOUT: pip werkt ook in de nieuwe omgeving niet.
        pause
        exit /b 1
    )
)
"%PYTHON_EXE%" -m pip install --upgrade pip
if errorlevel 1 (
    echo.
    echo FOUT: pip kon niet worden bijgewerkt.
    pause
    exit /b 1
)
"%PYTHON_EXE%" -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo FOUT: De benodigde onderdelen konden niet worden geinstalleerd.
    echo Controleer de internetverbinding en probeer het opnieuw.
    pause
    exit /b 1
)

REM Curriculumrubricering wordt na publicatie buiten deze lokale werkruimte uitgevoerd.
REM Daarom installeert of start de normale applicatiestarter geen Ollama-model.

REM Kies een vrije lokale poort. Een oudere Examenverwerker kan nog draaien
REM op poort 8000; die mag niet worden aangezien voor deze nieuwe versie.
REM We laten bestaande processen bewust ongemoeid en starten op 8001, 8002,
REM enzovoort. Zo wordt nooit onbedoeld een oude server geopend of afgesloten.
set "APP_PORT="
for /f %%P in ('powershell -NoProfile -Command "$p=8000; while($p -le 8010){try{$l=[System.Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback,$p);$l.Start();$l.Stop();Write-Output $p;exit 0}catch{$p++}};exit 1"') do set "APP_PORT=%%P"
if not defined APP_PORT (
    echo.
    echo FOUT: Geen vrije poort gevonden tussen 8000 en 8010.
    echo Sluit een oude lokale Examenverwerker of kies een andere poort.
    pause
    exit /b 1
)

REM De launcher opent de browser pas nadat Uvicorn en de applicatie gereed zijn.
REM Hij sluit de server automatisch wanneer het laatste browsertabblad sluit.
echo.
echo Examenverwerker wordt geinitialiseerd op http://127.0.0.1:%APP_PORT%
echo De webpagina opent zodra de server gereed is.
echo De console sluit automatisch wanneer het laatste browsertabblad wordt gesloten.
echo Ctrl+C blijft beschikbaar als noodstop.
echo.
"%PYTHON_EXE%" -m examenverwerker.launcher --host 127.0.0.1 --port %APP_PORT%

REM Alleen bij een fout blijft de melding zichtbaar; normale afsluiting sluit dit venster.
if errorlevel 1 (
    echo.
    echo De Examenverwerker is met een fout gestopt.
    pause
)
endlocal
