# NÉMESIS Visual Research Lab — Patio
## Visión clásica determinista: segmentación, bordes, descriptores, matching y flujo óptico

**Fecha de acceso de las fuentes:** 2026-12-01  
**Alcance:** investigación bibliográfica y de documentación oficial. No se implementó código ni se descargaron modelos pesados.

## Conclusión operativa

Para un mundo 2D pixel-art CPU-first y determinista, la opción más auditable es una cadena por capas: (1) preprocesado con reglas fijas y aritmética controlada, (2) segmentación binaria/por componentes conectados, (3) bordes Canny a una o pocas escalas, (4) descriptores geométricos y de gradiente sobre regiones, (5) matching por distancia con validación geométrica y (6) flujo óptico Lucas–Kanade escaso como señal temporal, dejando Farneback denso como segunda etapa experimental. Watershed debe quedar como herramienta condicionada por marcadores, no como segmentador autónomo.

La razón no es que estos métodos sean universalmente robustos. Es que sus supuestos, umbrales y fallos son visibles y medibles. En particular, el pixel-art rompe parte de las hipótesis de suavidad: los bordes cuantizados, regiones planas y animaciones por saltos pueden producir gradientes poco informativos o correspondencias ambiguas. Por ello, la salida del laboratorio debe incluir confianza, número de correspondencias, condición de la matriz local, porcentaje de píxeles válidos y causa de rechazo, nunca sólo una etiqueta.

## Hechos verificables

1. **Canny formula explícitamente un compromiso entre detección y localización.** El artículo original define criterios de detección, localización y respuesta única; para bordes escalón deriva un detector aproximado basado en máximos del gradiente de una imagen suavizada con Gaussiana. El propio artículo señala una incertidumbre natural entre detectar con buena relación señal/ruido y localizar con precisión. Esto hace que el radio de suavizado sea un parámetro semántico y no un detalle neutro. [1]

2. **Watershed es un proceso de inundación sobre una superficie de niveles de gris y puede sobresegmentar.** Beucher describe la transformación watershed, su aplicación a imágenes gradiente y el problema de la sobresegmentación; su metodología introduce marcadores y modificaciones homotópicas para controlar la partición. La documentación de OpenCV confirma que ruido e irregularidades crean sobresegmentación y que el modo basado en marcadores requiere distinguir foreground seguro, background seguro y región desconocida. [2] [3]

3. **Lucas–Kanade convierte el flujo óptico en un ajuste local sobredeterminado.** Bajo constancia de intensidad y movimiento similar en vecinos, las ecuaciones de varios píxeles de una ventana se resuelven por mínimos cuadrados. La documentación oficial de OpenCV advierte que el método falla con movimientos grandes en una sola escala y usa pirámides para convertirlos en desplazamientos pequeños. También filtra puntos mediante el autovalor mínimo de la matriz normal, una señal directa de que las zonas sin textura o con gradiente unidireccional están mal condicionadas. [4] [5]

4. **Farneback estima flujo denso mediante expansión polinómica local y refinamientos.** El artículo original aproxima vecindarios de ambos cuadros por polinomios cuadráticos, deriva el desplazamiento a partir de sus coeficientes y evalúa el método en la secuencia Yosemite. La API oficial expone los compromisos: ventanas mayores aumentan robustez y capacidad ante movimiento rápido pero suavizan el campo; vecindarios polinómicos mayores también producen campos más robustos y borrosos. [6] [5]

5. **SIFT ofrece invariancia a escala y rotación, no invariancia universal.** Lowe describe detección de extremos en espacio de escalas, localización, orientación y un descriptor de gradientes locales. Reporta robustez ante una gama sustancial de distorsión afín, cambio de punto de vista, ruido e iluminación, pero también observa límites concretos: en sus pruebas la rotación en profundidad fiable es menor para objetos 3D que para superficies planas, y el cambio de iluminación es más disruptivo en 3D. El método es clásico y CPU-viable, pero su coste y densidad de keypoints pueden ser excesivos para una escena pixel-art pequeña. [7]

6. **El matching depende tanto de la métrica como del descriptor y necesita rechazo de falsos positivos.** La documentación de OpenCV indica distancia L2 para descriptores como SIFT y distancia de Hamming para descriptores binarios como ORB/BRIEF/BRISK. También documenta cross-check como filtro de consistencia mutua y el ratio test de Lowe con los dos vecinos más cercanos. FLANN acelera la búsqueda aproximada en conjuntos grandes, pero su parámetro de búsquedas intercambia precisión por tiempo; por tanto, no es la primera opción si el conjunto es pequeño y la reproducibilidad bit-a-bit es prioritaria. [8]

7. **La segmentación por componentes conectados es una base explicable para regiones, pero no resuelve semántica.** En el flujo oficial de watershed, `connectedComponents` etiqueta las regiones de foreground seguro y usa enteros como marcadores; la separación depende previamente de umbralado, morfología y, en objetos en contacto, transformada de distancia. La documentación muestra que incluso el ejemplo controlado no separa perfectamente todos los objetos tocantes. Esto respalda usar componentes como observaciones geométricas, no como verdad del mundo. [3]

## Limitaciones relevantes para Patio

- **Cuantización del pixel-art.** Canny, SIFT y flujo óptico usan gradientes o aproximaciones locales. Píxeles planos, contornos de 1 píxel y paletas discretas reducen la información diferencial. Hipótesis de trabajo, no hecho demostrado en las fuentes: conviene medir versiones con y sin suavizado y con gradientes sobre luminancia y sobre índices de paleta, porque suavizar puede borrar sprites pequeños.
- **Ambigüedad sin ground truth.** Un matching geométricamente coherente puede ser incorrecto si hay patrones repetidos; un flujo con error bajo puede seguir un parche visualmente parecido. El agente debe conservar evidencias intermedias y rechazar cuando no haya suficiente soporte.
- **Determinismo numérico.** Las fuentes describen algoritmos, no garantizan igualdad entre arquitecturas o bibliotecas. Para experimentos reproducibles, fijar versión de biblioteca, orden de recorrido, tipo numérico, semillas cuando existan, umbrales, tamaño de ventana y criterio de terminación. Esto es una recomendación de ingeniería, no una propiedad garantizada por OpenCV.
- **Movimiento grande, oclusión y aparición/desaparición.** Lucas–Kanade requiere una aproximación local y constancia de intensidad; pirámides amplían el rango, pero no eliminan oclusiones ni cambios de apariencia. OpenCV advierte que un punto puede recibir una posición aparentemente cercana aunque el feature haya desaparecido, por lo que se necesita validación periódica y no sólo `status`.
- **Watershed sensible a los marcadores.** La segmentación depende de cómo se construyan foreground/background seguros. Un marcador derivado de umbrales fijos puede cambiar mucho con iluminación, paleta o sprites superpuestos. Usarlo como experimento de separación de objetos tocantes, no como detector universal.

## Recomendación concreta para el laboratorio

Construir un banco de pruebas sintético y reproducible con escenas Patio generadas por reglas: fondo, tiles, sprites con paleta fija, oclusión controlada, desplazamientos enteros y animación por estados. Cada frame debe conservar una representación de entrada y un registro de configuración. No usar ground truth durante la inferencia del agente; usarlo sólo fuera del agente, en el banco de evaluación, para medir error y calibrar umbrales.

La primera configuración recomendada es: escala nativa y una escala suavizada opcional; umbralado explícito más componentes conectados para propuestas de región; Canny para contornos; descriptores simples de región (bbox, centroide, área, relación de aspecto, perímetro, histograma de paleta) y, sólo cuando haya textura suficiente, SIFT u ORB; BFMatcher determinista con métrica acorde al descriptor, cross-check o ratio test y validación por consistencia geométrica; Lucas–Kanade piramidal escaso sobre esquinas/points con autovalor mínimo y validación forward-backward; Farneback denso sólo como experimento comparativo.

Registrar por frame: parámetros, tiempo CPU, cantidad de regiones, keypoints, matches candidatos/aceptados, error de descriptor, inliers geométricos, puntos de flujo válidos, error forward-backward y motivo de rechazo. Definir un estado `unknown`/`insufficient_evidence` cuando no se superen umbrales mínimos. La hipótesis central a someter a prueba es que en pixel-art pequeño la combinación de geometría de regiones + paleta + flujo escaso será más estable y barata que depender de descriptores locales densos; las fuentes no prueban esta hipótesis, por lo que debe tratarse como resultado experimental pendiente.

## Referencias

[1]: https://doi.org/10.1109/TPAMI.1986.4767851 "John Canny, A Computational Approach to Edge Detection, 1986"

[2]: https://digitalcommons.usu.edu/microscopy/vol1992/iss6/28/ "Serge Beucher, The Watershed Transformation Applied to Image Segmentation, 1992"

[3]: https://docs.opencv.org/3.3.1/d3/db4/tutorial_py_watershed.html "OpenCV, Image Segmentation with Watershed Algorithm, documentación oficial"

[4]: https://publications.ri.cmu.edu/storage/publications/pub_files/pub3/lucas_bruce_d_1981_1/lucas_bruce_d_1981_1.pdf "Bruce D. Lucas y Takeo Kanade, An Iterative Image Registration Technique with an Application to Stereo Vision, 1981"

[5]: https://docs.opencv.org/4.13.0/db/d7f/tutorial_js_lucas_kanade.html "OpenCV, Optical Flow, documentación oficial"

[6]: https://doi.org/10.1007/3-540-45103-X_50 "Gunnar Farnebäck, Two-Frame Motion Estimation Based on Polynomial Expansion, 2003"

[7]: https://www.cs.ubc.ca/~lowe/papers/ijcv04.pdf "David G. Lowe, Distinctive Image Features from Scale-Invariant Keypoints, 2004"

[8]: https://docs.opencv.org/3.3.0/dc/dc3/tutorial_py_matcher.html "OpenCV, Feature Matching, documentación oficial"
