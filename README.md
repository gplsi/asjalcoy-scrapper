# asjalcoy-scrapper

Script para descargar los audios del canal de YouTube de la Associació de Sant Jordi d'Alcoi (`@asjalcoy5528`), generar un índice JSON y preparar un dataset de MP3.

## Qué hace

- Descarga el canal completo con `yt-dlp`.
- Extrae el audio en MP3 y lo guarda en `mp3/{titulo}.mp3`.
- Registra la metadata bruta en `index_raw.jsonl`: `title` y `duration`.
- Genera `index.json` con los MP3 que existen en el disco.
- Elimina o descarta audios por debajo de una duración mínima y genera `index_limpio.json`.
- Usa `download_archive.txt` para evitar redescargas en ejecuciones sucesivas.

## Requisitos

- Python 3.10+.
- `yt-dlp` disponible en `PATH`.
- `ffmpeg` disponible en `PATH`.
- Node.js, requerido por la configuración de `yt-dlp` usada para YouTube.

Instalación rápida de `yt-dlp`:

```powershell
pip install yt-dlp
```

`ffmpeg` y Node.js deben instalarse aparte si no están ya disponibles en el sistema.

## Ejecución recomendada

El flujo se lanza desde un único script Python. Sin parámetros, pregunta qué acción ejecutar:

```powershell
python .\run_pipeline.py
```

Para descargar, generar índice y limpiar audios de menos de 60 segundos:

```powershell
python .\run_pipeline.py all
```

Si YouTube solicita una sesión válida, puede usarse un fichero de cookies propio:

```powershell
python .\run_pipeline.py all --cookies-file C:\ruta\youtube-cookies.txt
```

O intentar leer las cookies directamente desde el navegador:

```powershell
python .\run_pipeline.py all --cookies-from-browser chrome
```

## Comandos disponibles

```powershell
python .\run_pipeline.py download
python .\run_pipeline.py index
python .\run_pipeline.py clean --min-duration 60
python .\run_pipeline.py clean --min-duration 60 --keep-files
python .\run_pipeline.py all --cookies-from-browser chrome
```

`--keep-files` conserva los MP3 cortos en disco y solo los descarta del índice limpio.

## Salidas

- `mp3/{titulo}.mp3`: audios descargados.
- `index_raw.jsonl`: metadata emitida por `yt-dlp` durante la descarga.
- `index.json`: índice generado a partir de la metadata y los MP3 presentes.
- `index_limpio.json`: índice tras aplicar la duración mínima.
- `download_archive.txt`: histórico usado por `yt-dlp` para no redescargar vídeos.

## Cookies

Para descargar desde YouTube puede ser necesario usar cookies de una sesión válida. Cada usuario debe generar su propio fichero de cookies, por ejemplo con `Get cookies locally` u otra extensión similar para Chrome, y pasarlo al script con `--cookies-file`.

No se incluye ningún fichero de cookies en el proyecto, y al ser tan pocos archivos, pueden no ser necesarios.

## Referencia
- Por favor, cita este script usando la siguiente entrada BibTex:
```
@misc{scraper_asjalcoy_2026,
  author       = {Garc\'ia Cerd\'a, Ra\'ul and Mu{\~n}oz Guillena, Rafael},
  title        = {ASJALCOY Scraper}, 
  year         = {2026},
  institution  = {Language and Information Systems Group (GPLSI) and Centro de Inteligencia Digital (CENID), University of Alicante (UA)},
  howpublished = {\url{https://github.com/gplsi/asjalcoy-scrapper}}
}
```

## Financiación

Este trabajo está financiado por el Ministerio para la Transformación Digital y de la Función Pública, cofinanciado por la UE - NextGenerationEU, en el marco del proyecto Desarrollo de Modelos ALIA.

## Agradecimientos

Expresamos nuestro agradecimiento a todas las personas e instituciones que han contribuido al desarrollo de este recurso.

Agradecimientos especiales a:

[Proveedores de datos]

[Proveedores de soporte tecnológico]

Asimismo, reconocemos las contribuciones financieras, científicas y técnicas del Ministerio para la Transformación Digital y de la Función Pública – Financiado por la UE – NextGenerationEU dentro del marco del proyecto Desarrollo de Modelos ALIA.

## Aviso legal

Tenga en cuenta que los datos pueden contener sesgos u otras distorsiones no deseadas. Cuando terceros desplieguen sistemas o presten servicios basados en estos datos, o los utilicen directamente, serán responsables de mitigar los riesgos asociados y de garantizar el cumplimiento de la normativa aplicable, incluida aquella relacionada con el uso de la Inteligencia Artificial.

La Universidad de Alicante, como propietaria y creadora del conjunto de datos, no será responsable de los resultados derivados del uso por parte de terceros.

## Licencia

Este proyecto se distribuye bajo la licencia Apache 2.0.
