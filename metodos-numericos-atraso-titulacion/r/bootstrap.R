# Bootstrap percentil y BCa desde cero, vectorizado, y comparación con boot.
#
# Autor: Jorge Álvarez Ossandón
#
# Estadísticos: media del atraso y brecha hombre - mujer (en semestres).
# B = 10 000 réplicas, remuestreo simple de titulados, semilla 42.
# La aceleración del BCa se obtiene con el jackknife de un caso, que para
# medias tiene forma cerrada. Al final se repite el cálculo con el paquete
# boot (incluido en R) como referencia.
#
# Desde la carpeta del proyecto:
#   Rscript r/bootstrap.R

B <- 10000
BLOQUE <- 100
ALFA <- 0.05
set.seed(42)

datos <- read.csv(file.path("datos", "atraso_titulacion.csv"))
atraso <- datos$atraso
mujer <- datos$mujer == 1
n <- length(atraso)

# Interpolación lineal entre estadísticos de orden (tipo 7 de Hyndman y Fan)
percentil <- function(x, p) {
  x <- sort(x)
  h <- (length(x) - 1) * p
  i <- floor(h)
  if (i + 1 >= length(x)) return(x[length(x)])
  x[i + 1] + (h - i) * (x[i + 2] - x[i + 1])
}

intervalos <- function(estimado, replicas, jack, alfa = ALFA) {
  z0 <- qnorm(mean(replicas < estimado))            # sesgo
  u <- mean(jack) - jack
  a <- sum(u^3) / (6 * sum(u^2)^1.5)                # aceleración
  z <- qnorm(c(alfa / 2, 1 - alfa / 2))
  p <- pnorm(z0 + (z0 + z) / (1 - a * (z0 + z)))
  c(estimado = estimado, ee = sd(replicas),
    perc_inf = percentil(replicas, alfa / 2), perc_sup = percentil(replicas, 1 - alfa / 2),
    bca_inf = percentil(replicas, p[1]), bca_sup = percentil(replicas, p[2]))
}

inicio <- Sys.time()

# Estimados en la muestra completa
media <- mean(atraso)
brecha <- mean(atraso[!mujer]) - mean(atraso[mujer])

# Réplicas bootstrap, por bloques: cada columna es una muestra completa
rep_media <- numeric(B)
rep_brecha <- numeric(B)
for (desde in seq(1, B, by = BLOQUE)) {
  cols <- desde:min(desde + BLOQUE - 1, B)
  idx <- matrix(sample.int(n, n * length(cols), replace = TRUE), nrow = n)
  x <- matrix(atraso[idx], nrow = n)
  m <- matrix(mujer[idx], nrow = n)
  rep_media[cols] <- colMeans(x)
  rep_brecha[cols] <- colSums(x * !m) / colSums(!m) - colSums(x * m) / colSums(m)
}

# Jackknife de un caso, en forma cerrada
s_h <- sum(atraso[!mujer]); n_h <- sum(!mujer)
s_m <- sum(atraso[mujer]);  n_m <- sum(mujer)
jack_media <- (sum(atraso) - atraso) / (n - 1)
jack_brecha <- ifelse(mujer,
                      s_h / n_h - (s_m - atraso) / (n_m - 1),
                      (s_h - atraso) / (n_h - 1) - s_m / n_m)

im <- intervalos(media, rep_media, jack_media)
ib <- intervalos(brecha, rep_brecha, jack_brecha)
segundos <- as.numeric(difftime(Sys.time(), inicio, units = "secs"))

tabla <- data.frame(estadistico = c("media_atraso", "brecha_hombre_mujer"),
                    rbind(im, ib), segundos = segundos, row.names = NULL)
write.csv(tabla, file.path("resultados", "bootstrap_r.csv"), row.names = FALSE)

cat(sprintf("Bootstrap en R  (n = %d, B = %d, %.2f s)\n", n, B, segundos))
cat(sprintf("%-22s %9s %9s %21s %21s\n", "Estadistico", "Estimado", "EE", "IC percentil", "IC BCa"))
for (k in 1:2) {
  r <- list(im, ib)[[k]]
  cat(sprintf("%-22s %9.3f %9.4f   [%7.3f; %7.3f]   [%7.3f; %7.3f]\n",
              c("Media del atraso", "Brecha hombre-mujer")[k],
              r[1], r[2], r[3], r[4], r[5], r[6]))
}
cat("Guardado: resultados/bootstrap_r.csv\n")

# Referencia: paquete boot, media del atraso
library(boot)
set.seed(42)
inicio <- Sys.time()
ref <- boot(atraso, function(x, i) mean(x[i]), R = B)
# Influencias empíricas a partir del jackknife ya calculado (evita n ajustes)
L <- (n - 1) * (mean(jack_media) - jack_media)
ic <- boot.ci(ref, conf = 1 - ALFA, type = c("perc", "bca"), L = L)
cat(sprintf("\nReferencia boot (media, %.2f s):  percentil [%.3f; %.3f]   BCa [%.3f; %.3f]\n",
            as.numeric(difftime(Sys.time(), inicio, units = "secs")),
            ic$percent[4], ic$percent[5], ic$bca[4], ic$bca[5]))