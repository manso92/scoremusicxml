# Score to MusicXML

Aplicacion de escritorio en Python para convertir partituras en imagen o PDF a MusicXML usando:

- PySide6 para la interfaz.
- OpenCV para preprocesado de imagen.
- Audiveris como motor OMR ejecutado por linea de comandos.
- music21 para validar el MusicXML generado.
- PyInstaller para empaquetado.

## Estructura

```text
score-to-musicxml/
  app/
    main.py
    ui/
      main_window.py
    services/
      image_preprocess.py
      audiveris_runner.py
      musicxml_validator.py
    workers/
      conversion_worker.py
    config.py
  tests/
  requirements.txt
  pyinstaller.spec
  README.md
```

## Requisitos previos

- Python 3.11 o superior.
- Java 17 o superior recomendado para Audiveris.
- Audiveris instalado localmente.

## Instalar dependencias Python

### Windows

```powershell
cd score-to-musicxml
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### macOS y Linux

```bash
cd score-to-musicxml
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Instalar Audiveris

Audiveris puede instalarse desde su pagina oficial o su repositorio:

- Sitio: https://audiveris.github.io/
- GitHub: https://github.com/Audiveris/audiveris

Ejemplos de ubicacion del ejecutable:

- Windows: `C:\Program Files\Audiveris\bin\Audiveris.bat`
- macOS: `/Applications/Audiveris.app/Contents/MacOS/Audiveris`
- Linux: `/opt/audiveris/bin/Audiveris`

Al abrir la app, usa el boton **Configurar Audiveris** para guardar esa ruta en el archivo local de configuracion.

## Ejecutar la aplicacion

```powershell
cd score-to-musicxml
python -m app.main
```

## Flujo de uso

1. Arrastra una imagen o PDF de partitura a la ventana, o usa **Seleccionar archivo**.
2. Configura la ruta del ejecutable de Audiveris con **Configurar Audiveris**.
3. Elige donde guardar el resultado con **Guardar como...**.
4. Pulsa **Convertir a MusicXML**.
5. Revisa el estado, los mensajes de error y el resultado final.

## Logs y configuracion local

La aplicacion guarda configuracion y logs en una carpeta local por sistema operativo:

- Windows: `%LOCALAPPDATA%\ScoreToMusicXML`
- macOS: `~/Library/Application Support/ScoreToMusicXML`
- Linux: `${XDG_CONFIG_HOME:-~/.config}/score-to-musicxml`

Archivos relevantes:

- `config.json`: ruta de Audiveris y ultimos directorios usados.
- `logs/app.log`: log rotativo con errores y conversiones.

## Tests basicos

```powershell
cd score-to-musicxml
pytest
```

## Empaquetado con PyInstaller

### Generar ejecutable

```powershell
cd score-to-musicxml
pyinstaller pyinstaller.spec --noconfirm
```

El ejecutable quedara en:

- Windows: `dist/score-to-musicxml/score-to-musicxml.exe`
- macOS y Linux: `dist/score-to-musicxml/score-to-musicxml`

## Manejo de errores incluido

- Validacion del ejecutable de Audiveris antes de convertir.
- Preprocesado con mensajes claros si la imagen no puede leerse.
- Captura de errores del proceso CLI de Audiveris.
- Validacion del MusicXML con music21 antes de copiarlo al destino final.
- Registro en archivo log para diagnostico.

## Notas tecnicas

- La UI no se bloquea durante la conversion: usa `QThread`.
- Las rutas se manejan con `pathlib.Path`.
- Para PDFs, el preprocesado raster se omite y se delega el archivo directamente a Audiveris.
- La vista previa PDF usa `PySide6.QtPdf` cuando esta disponible en el entorno.
