# Jackknife por institución desde cero, vectorizado.
#
# Autor: Jorge Álvarez Ossandón
#
# Estadístico: brecha hombre - mujer en el atraso (semestres).
# Se excluye una universidad a la vez (G = 55) y se recalcula la brecha.
# Las sumas por universidad se acumulan con rowsum, así todas las
# exclusiones salen de restas vectoriales, sin recorrer los datos 55 veces.
# El error estándar jackknife se compara con el de Welch, que supone
# titulados independientes.
#
# Desde la carpeta del proyecto:
#   Rscript r/jackknife.R

datos <- read.csv(file.path("datos", "atraso_titulacion.csv"))
atraso <- datos$atraso
mujer <- datos$mujer == 1
inicio <- Sys.time()

# Sumas y conteos por universidad (una fila por universidad)
sumas <- rowsum(cbind(s_h = atraso * !mujer, s_m = atraso * mujer,
                      n_h = !mujer, n_m = mujer), group = datos$institucion)
G <- nrow(sumas)
tot <- colSums(sumas)

brecha <- tot[["s_h"]] / tot[["n_h"]] - tot[["s_m"]] / tot[["n_m"]]

# Brecha sin cada universidad
sin_una <- (tot[["s_h"]] - sumas[, "s_h"]) / (tot[["n_h"]] - sumas[, "n_h"]) -
           (tot[["s_m"]] - sumas[, "s_m"]) / (tot[["n_m"]] - sumas[, "n_m"])

# Error estándar jackknife y de Welch
ee_jack <- sqrt((G - 1) / G * sum((sin_una - mean(sin_una))^2))
ee_welch <- sqrt(var(atraso[!mujer]) / sum(!mujer) + var(atraso[mujer]) / sum(mujer))
segundos <- as.numeric(difftime(Sys.time(), inicio, units = "secs"))

write.csv(data.frame(estadistico = "brecha_hombre_mujer", estimado = brecha,
                     ee_jackknife = ee_jack, ee_welch = ee_welch, razon = ee_jack / ee_welch,
                     minimo_sin_una = min(sin_una), maximo_sin_una = max(sin_una),
                     segundos = segundos),
          file.path("resultados", "jackknife_r.csv"), row.names = FALSE)

cat(sprintf("Jackknife por institucion en R  (G = %d universidades, %.4f s)\n", G, segundos))
cat(sprintf("Brecha hombre-mujer:       %.3f\n", brecha))
cat(sprintf("EE jackknife:              %.4f\n", ee_jack))
cat(sprintf("EE Welch:                  %.4f\n", ee_welch))
cat(sprintf("Razon jackknife / Welch:   %.2f\n", ee_jack / ee_welch))
cat(sprintf("Brecha sin una univ.:      entre %.3f y %.3f\n", min(sin_una), max(sin_una)))
cat("Guardado: resultados/jackknife_r.csv\n")