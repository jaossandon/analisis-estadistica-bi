# Plan: analisis-estadistica-bi

## Objetivo
Repositorio paraguas del área 1 del portafolio (Análisis, estadística y BI).
Reúne en un solo lugar los proyectos de análisis exploratorio, SQL, estadística
y dashboards, cada uno en su propia subcarpeta. Los repositorios originales
siguen publicados sin cambios.

## Proyectos incluidos
| Subcarpeta | Tema | Datos | Herramientas | Estado |
|---|---|---|---|---|
| accidentabilidad-laboral-chile-eda-sql | Accidentabilidad laboral en Chile | Anuarios SUSESO 2014-2025 | Python, SQL, Seaborn | Copiado desde repo original |
| atraso-titulacion-universitaria-chile | Atraso en la titulación universitaria | Datos públicos de educación superior | Python, Seaborn | Copiado desde repo original |
| dashboard-accidentabilidad-powerbi-tableau-looker | Dashboard de accidentabilidad | Tabla limpia del proyecto SUSESO | Power BI, Tableau Public, Looker Studio | Nuevo |
| (próximamente) modelos estadísticos y métodos estocásticos | Por definir | Por definir | Python, R | En desarrollo |

## Estructura
analisis-estadistica-bi/
├── README.md
├── plan.md
├── .gitignore
├── accidentabilidad-laboral-chile-eda-sql/
├── atraso-titulacion-universitaria-chile/
└── dashboard-accidentabilidad-powerbi-tableau-looker/
    ├── README.md
    ├── datos/        (CSV exportado desde el proyecto SUSESO)
    ├── powerbi/      (archivo .pbix)
    ├── tableau/      (archivo .twbx)
    ├── looker/       (link al informe)
    └── capturas/     (PNG de cada dashboard)

## Indicadores del dashboard
Tasa de accidentabilidad por año, sector económico, región, sexo y mutualidad:

$$
T_a = \frac{A}{N} \times 100
$$

donde $A$ es el número de accidentes del trabajo y $N$ el número promedio de
trabajadores protegidos. Además: días perdidos promedio por accidente y tasa
de fatalidad por cada $100\,000$ trabajadores.

## Reglas
- Cada subcarpeta tiene su propio requirements.txt con versiones exactas.
- Un .venv propio en cada subcarpeta, porque las versiones de librerías difieren entre proyectos. Todos ignorados por git.
- Rutas relativas revisadas para que cada notebook corra desde su subcarpeta.
- Cada dashboard incluye archivo fuente, capturas y link en vivo.
- Plantilla única de README en cada subcarpeta.

## Pasos
1. Carpeta, git init y primer commit (plan.md, README base, .gitignore).
2. Crear repo vacío en GitHub y conectar remote.
3. git subtree add del repo de accidentabilidad.
4. git subtree add del repo de atraso en la titulación.
5. Revisar rutas relativas y requirements.txt por subcarpeta.
6. Exportar CSV limpio y armar dashboard en Power BI.
7. Publicar el mismo dashboard en Tableau Public.
8. Armar el informe en Looker Studio (si alcanza hoy; si no, queda "en desarrollo").
9. README del área con tabla de proyectos, push final y About.