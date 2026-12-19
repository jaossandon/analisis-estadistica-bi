# Monte Carlo de potencia desde cero, vectorizado, y comparación con t.test.
#
# Autor: Jorge Álvarez Ossandón
#
# Pregunta: con cohortes de n titulados, ¿con qué probabilidad la prueba t
# de Welch (alfa = 0,05) detecta la brecha de atraso entre hombres y mujeres?
#
# Modelo de simulación (parámetros del proyecto original):
#   sexo   ~ Bernoulli, P(mujer) = 0,5628
#   atraso ~ binomial negativa por sexo, generada como mezcla gamma-Poisson:
#            lambda ~ Gamma(r, (1 - p) / p),  Y | lambda ~ Poisson(lambda)
#            hombres r = 0,6264, p = 0,1354;  mujeres r = 0,6186, p = 0,1743
# R = 10 000 cohortes por tamaño, semilla 42. La prueba de Welch se programa
# a mano sobre matrices (una fila por cohorte). Como referencia, se repite
# con rnbinom y t.test.
#
# Desde la carpeta del proyecto:
#   Rscript r/montecarlo.R

R <- 10000
ALFA <- 0.05
P_MUJER <- 0.5628
PAR <- list(h = c(r = 0.6264, p = 0.1354), m = c(r = 0.6186, p = 0.1743))
tamanos <- c(50, 100, 200, 500, 1000)
set.seed(42)

# Binomial negativa como mezcla gamma-Poisson, en una matriz R x n
binomial_negativa <- function(n, par) {
  lambda <- rgamma(R * n, shape = par[["r"]], scale = (1 - par[["p"]]) / par[["p"]])
  matrix(rpois(R * n, lambda), nrow = R)
}

# Media, varianza muestral y tamaño por fila, solo en las celdas del grupo
momentos <- function(y, grupo) {
  cuenta <- rowSums(grupo)
  m <- rowSums(y * grupo) / cuenta
  s2 <- rowSums(((y - m) * grupo)^2) / (cuenta - 1)
  list(m = m, s2 = s2, n = cuenta)
}

resultados <- data.frame()
cat(sprintf("Monte Carlo de potencia en R  (R = %d cohortes por tamano)\n", R))
cat(sprintf("%8s %14s %14s %10s\n", "n", "Potencia (%)", "EE MC (pp)", "Segundos"))
total <- Sys.time()

for (n in tamanos) {
  inicio <- Sys.time()
  mujer <- matrix(runif(R * n) < P_MUJER, nrow = R)
  y <- ifelse(mujer, binomial_negativa(n, PAR$m), binomial_negativa(n, PAR$h))

  h <- momentos(y, !mujer)
  m <- momentos(y, mujer)
  e_h <- h$s2 / h$n
  e_m <- m$s2 / m$n
  t <- (h$m - m$m) / sqrt(e_h + e_m)
  gl <- (e_h + e_m)^2 / (e_h^2 / (h$n - 1) + e_m^2 / (m$n - 1))
  p <- 2 * pt(-abs(t), gl)

  validas <- h$n >= 2 & m$n >= 2
  pot <- mean(p[validas] < ALFA)
  ee <- sqrt(pot * (1 - pot) / R)
  seg <- as.numeric(difftime(Sys.time(), inicio, units = "secs"))
  resultados <- rbind(resultados, data.frame(n = n, potencia_pct = 100 * pot,
                                             ee_mc_pct = 100 * ee, segundos = seg))
  cat(sprintf("%8d %14.2f %14.2f %10.2f\n", n, 100 * pot, 100 * ee, seg))
}
write.csv(resultados, file.path("resultados", "montecarlo_r.csv"), row.names = FALSE)
cat(sprintf("Total: %.2f s\nGuardado: resultados/montecarlo_r.csv\n",
            as.numeric(difftime(Sys.time(), total, units = "secs"))))

# Referencia: rnbinom y t.test, cohortes de n = 200
inicio <- Sys.time()
rechazos <- replicate(R, {
  mujer <- runif(200) < P_MUJER
  y <- ifelse(mujer, rnbinom(200, size = PAR$m[["r"]], prob = PAR$m[["p"]]),
                     rnbinom(200, size = PAR$h[["r"]], prob = PAR$h[["p"]]))
  t.test(y[!mujer], y[mujer])$p.value < ALFA
})
cat(sprintf("\nReferencia rnbinom + t.test (n = 200, %.2f s):  potencia %.2f %%\n",
            as.numeric(difftime(Sys.time(), inicio, units = "secs")), 100 * mean(rechazos)))