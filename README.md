# Elasticidad precio-demanda del zumo de naranja refrigerado

**Estimación de una elasticidad de demanda identificada a partir de datos de scanner de Dominick's Finer Foods, comparando dos estrategias de identificación (coste vs. promoción).**

---

## El problema

Estimar cuánto cae la demanda cuando sube el precio parece trivial, en defintiva se hace una regresión log(cantidad) sobre log(precio) y el coeficiente es la elasticidad, aunque en realidad no es tan fácil. Esto se debe a que el **Precio y la cantidad se determinan a la vez** —la oferta y la demanda se cruzan en el mercado—, así que un OLS ingenuo no mide la elasticidad de demanda, si no que mezcla el movimiento de las dos curvas. Cuando hay un shock de demanda positivo, el minorista tiende a no subir el precio, de modo que precio alto y cantidad alta aparecen juntos y el OLS sesga la elasticidad **hacia cero**.

Para identificar la curva de demanda hace falta un **instrumento**: algo que mueva el precio pero que no afecte a la cantidad salvo a través del precio (restricción de exclusión).

## Los datos

Datos de scanner semanales a nivel tienda de **Dominick's Finer Foods (DFF)**, cadena de supermercados del área de Chicago, categoría de zumo de naranja refrigerado. ~780.000 observaciones tras limpieza (un 2,7% de filas eliminadas por valores implausibles, con criterios declarados en el script), sobre 91 tiendas, 121 semanas, 165 productos (UPC) y 7 marcas.

| Variable | Rol en el modelo |
|---|---|
| `move` | Cantidad vendida (Q) |
| `reprice` | Precio minorista (P) |
| `whprice` | Precio mayorista → **instrumento de coste** |
| `prom` | Promoción (0/1) → **instrumento de promoción** |
| `upc`, `store`, `week` | Efectos fijos (producto, tienda, semana) |

Los efectos fijos de producto son esenciales: sin ellos, la "elasticidad" confundiría que las marcas premium venden menos por ser caras (calidad) con la respuesta al precio. Con efectos fijos de producto, la identificación viene de cómo varía el precio del **mismo** producto a lo largo del tiempo y entre tiendas.

## La estrategia de identificación

Se montan y comparan **dos instrumentos**, que es donde está el verdadero ejercicio econométrico:

1. **IV de coste (precio mayorista).** El coste mayorista desplaza el precio minorista por el lado de la oferta y, en principio, no entra en la demanda del consumidor. Es la exclusión más limpia.
2. **IV de promoción.** La promoción baja el precio, pero **suele venir acompañada de folleto o expositor**, que mueven la demanda *directamente* (llaman la atención, inducen acumulación). Eso amenaza la restricción de exclusión.

La hipótesis: si las dos identificaciones coinciden, refuerzan el resultado; si divergen, la divergencia *misma* es informativa.

## Resultados

![Resultados](elasticidad_resultados.png)

| Especificación | Elasticidad | IC 95% | F 1ª etapa |
|---|---|---|---|
| OLS (sesgado) | −3,29 | [−3,36; −3,22] | — |
| **IV coste (mayorista)** | **−3,81** | **[−3,91; −3,71]** | **8.637** |
| IV promoción | −5,01 | [−5,13; −4,88] | 12.084 |

*Efectos fijos de producto + tienda + semana; errores clúster por tienda (91 clústeres).*

Tres lecturas:

- **El OLS subestima la elasticidad.** El IV de coste (−3,81) es más elástico que el OLS (−3,29): justo el sesgo hacia cero que predice la simultaneidad. Aislar la variación de precio de origen mayorista corrige el sesgo. Esta es la demostración del sentido de todo el ejercicio.
- **El IV de promoción sobreestima.** Da −5,01, más elástico aún. La explicación más plausible es que la promoción no cumple la exclusión: parte de la subida de ventas en promoción no es respuesta al precio, sino al folleto y el expositor, y el instrumento se lo atribuye erróneamente al precio. La brecha entre −5,01 y −3,81 es, en esencia, una medida de esa violación de exclusión.
- **El instrumento de coste es fortísimo** (F de primera etapa ≈ 8.600, muy por encima de cualquier umbral de instrumento débil), así que el problema de la estimación no es de potencia sino de supuesto de exclusión.

**Conclusión defendible:** la elasticidad precio-demanda creíble del zumo refrigerado en Dominick's ronda **−3,8** (identificación por coste): cada 1% de subida de precio reduce las unidades vendidas en torno a un 3,8%. Ojo con la regla de tres para cambios grandes: para una subida discreta del 10%, el propio modelo log-log implica una caída de ~30% ((1,10)^−3,81 − 1 ≈ −0,30), no del 38%; la elasticidad es una pendiente local, no una proporción extrapolable. En todo caso, es una demanda muy elástica, coherente con producto de marca a nivel de tienda, donde hay mucha sustitución entre marcas y establecimientos.

### Robustez

- **Bajo distintos efectos fijos** el IV de coste se mueve poco: −3,52 (solo producto) → −3,80 (producto+semana) → −3,81 (producto+semana+tienda). Estable una vez se controla la estacionalidad semanal.
- **Por marca**, las dos líderes están bien identificadas y son muy elásticas (Tropicana −5,4; Minute Maid −5,0; primera etapa fuerte). Las marcas con menor cuota salen todavía más elásticas (Florida −10,3, F=44; la marca blanca DOM −13,6, F=555): el patrón —a menor cuota, mayor elasticidad residual— es económicamente coherente, aunque las magnitudes extremas piden cautela (pocos UPC y menos variación de coste por producto). **HH es el único caso de instrumento débil** (F≈0,6): su coste apenas varía y su estimación (−19,8, con un IC que va de −69 a +29) no debe interpretarse. Tratarla como fiable sería el error clásico que este análisis evita.

## Límites del análisis

- **La exclusión del instrumento de coste no es verificable.** Si Dominick's ajustara sus márgenes anticipando la demanda local, el precio mayorista podría correlacionar con shocks de demanda. El argumento a favor es que los precios mayoristas los fija sobre todo el fabricante a escala nacional, poco sensibles a la demanda semanal de una cadena; pero no es una prueba, es un supuesto razonable. Reduce la confianza en el valor exacto, no en la dirección del resultado.
- **El coste de DFF es, según su documentación, un coste medio de adquisición** (promedio suavizado del inventario), no el precio de reposición al día. Como error de medición clásico en el instrumento, esto debilita la primera etapa pero no sesga el IV; con F ≈ 8.600, en la práctica es irrelevante.
- **La forma log-log impone elasticidad constante.** El −3,8 es un promedio local en el rango de precios observado, no una ley para cualquier precio.
- El **IV de promoción** conviene leerlo como una **cota superior** de la magnitud, no como una estimación alternativa igual de válida.
- Es un ejercicio de cartera/exploratorio, si la identificación es seria, pero no sustituye a un estudio con validación adicional antes de usarlo para una decisión de precios real.

## Por qué esto importa para una decisión de precios

Una elasticidad de −3,8 nos dice que en esta categoría **subir precios de forma agresiva destruye ingresos**, porque el volumen que se pierde supera con creces al margen que se gana por unidad. Y la diferencia entre hacerlo bien o mal no es menor, donde el OLS habría dado −3,3, y decidir una política de precios sobre una elasticidad mal identificada es exactamente cómo se dejan ingresos sobre la mesa. Estimar la elasticidad *correcta* —separando la respuesta real al precio del efecto de las promociones— es lo que convierte un número en la decisión correcta.

## Reproducir

```bash
pip install pandas numpy pyhdfe linearmodels matplotlib
python analisis_elasticidad.py   # descarga los datos (~64 MB), estima y guarda los CSV
python figura.py                 # genera la figura del README a partir de los CSV
```

## Fuente

James M. Kilts Center for Marketing, University of Chicago Booth School of Business — Dominick's Finer Foods dataset. Datos para uso académico/formativo; se agradece la fuente según sus condiciones.
