# rumbo-data

Horarios de transporte público que descarga la app [Rumbo](https://get-rumbo.com.co), hechos a partir de los datos abiertos
de cada ciudad. `manifest.json` dice cuál es el archivo vigente de cada una; los archivos están en
[Releases](https://github.com/FiftySevenDev/rumbo-data/releases).

*Transit schedules for the Rumbo app, built from each agency's official open data. Sources and licences are listed below.*

## Fuentes y licencias

Los datos pertenecen a las entidades que los publican. Cada ciudad conserva las condiciones de su fuente:

| Ciudad | Datos | Fuente | Licencia |
|---|---|---|---|
| Bogotá | Rutas, paradas y horarios (GTFS) | TRANSMILENIO S.A., [gtfs.transmilenio.gov.co](https://gtfs.transmilenio.gov.co) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es), confirmada por escrito por TRANSMILENIO S.A. el 29 de diciembre de 2026 |
| Bogotá | [Estaciones troncales](https://www.arcgis.com/home/item.html?id=5365d814bbdd4062a59234eea7d70db7) | TRANSMILENIO S.A., [portal de datos abiertos](https://datosabiertos-transmilenio.hub.arcgis.com) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) |
| Medellín | [GTFS Metro de Medellín 2025](https://www.arcgis.com/home/item.html?id=929fbd2dbfbf493ab44935577e8fbff6) | Metro de Medellín, [portal de datos abiertos](https://datosabiertos-metrodemedellin.opendata.arcgis.com) | Publicados como datos abiertos; el conjunto no indica una licencia |
| Cali | [GTFS Metro Cali](https://www.arcgis.com/home/item.html?id=163af9c688444778b74150cd84f64a8b) y [estaciones](https://www.arcgis.com/home/item.html?id=2ed306fa59bf492dacf50403c8092a09) | Metro Cali S.A., ArcGIS Online | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.es) |
| Cali | Direcciones de paradas y nombres de rutas | Metro Cali S.A., ArcGIS Online | Capas públicas; no indican una licencia |

En Colombia, la [Ley 1712 de 2014](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=56882) define los datos
abiertos como los que las entidades ponen a disposición de cualquiera, de forma libre, para que terceros los reutilicen.

### Citas

- Estaciones de Bogotá. Fuente: TRANSMILENIO S.A: www.transmilenio.gov.co
- Horario de Bogotá. Fuente: TRANSMILENIO S.A. - Portal de Datos Abiertos. Conjunto de datos «GTFS». Consultado en diciembre de 2026.
  Disponible en: https://datosabiertos-transmilenio.hub.arcgis.com
- Fuente: Empresa de Transporte Masivo del Valle de Aburrá – Metro de Medellín Ltda. Conjunto «GTFS Metro de Medellín 2025»,
  datosabiertos-metrodemedellin.opendata.arcgis.com (versión del 3 de febrero de 2025). Datos adaptados por Rumbo, aplicación
  no oficial del Metro de Medellín.
- Estado de las líneas (rama `estado`): Metro de Medellín, www.metrodemedellin.gov.co, revisado cada varios minutos.
- Metro Cali S.A. – GTFS y Estacion de Parada. Fuente: ArcGIS Online. Fecha de consulta: diciembre de 2026.

## Qué cambia Rumbo

Los archivos no son los originales. Rumbo:

- quita lo que la app no usa y reorganiza rutas, paradas y horarios en CSV más livianos;
- simplifica los trazados;
- unifica mayúsculas y corrige errores de escritura en algunos nombres.

## Si quieres usar estos datos

- Lo mejor es ir a la fuente oficial: allí están completos y al día.
- Si usas estos archivos, cita a la entidad, no solo a Rumbo, y respeta las condiciones de la tabla. Este repositorio no
  agrega una licencia propia ni da permisos que la fuente no dé.
- Se ofrecen tal cual, sin garantía de que estén completos, exactos o vigentes.

## Aviso

Rumbo es una app independiente. No es oficial ni está afiliada a TRANSMILENIO S.A., el Metro de Medellín, Metro Cali S.A. ni las
alcaldías de esas ciudades, y ninguna de ellas la respalda.

Si representas a una de estas entidades y quieres corregir o retirar algo, abre un
[issue](https://github.com/FiftySevenDev/rumbo-data/issues).
