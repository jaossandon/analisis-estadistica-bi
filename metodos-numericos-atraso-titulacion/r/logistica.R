# Regresión logística por Newton-Raphson (IRLS) desde cero, y comparación con glm.
#
# Autor: Jorge Álvarez Ossandón
#
# Modelo: P(atraso alto) en función de sexo, edad de ingreso, área de
# conocimiento y jornada (16 parámetros). Categorías de referencia: hombre,
# Administración y Comercio, A Distancia.
#
# Cada iteración resuelve (X' W X) d = X' (y - pi), con W = diag(pi (1 - pi)),
# con la descomposición de Cholesky (chol, backsolve, forwardsolve). Se
# detiene cuando el mayor cambio en los coeficientes es menor que 1e-10.
# Los errores estándar salen de la diagonal de (X' W X)^(-1).
# Al final se ajusta el mismo modelo con glm (glm.fit, tolerancia 1e-14) como
# referencia.
#
# Desde la carpeta del proyecto:
#   Rscript r/logistica.R

datos <- read.csv(file.path("datos", "atraso_titulacion.csv"))
dicc <- read.csv(file.path("datos", "diccionario.csv"), fileEncoding = "UTF-8")
areas <- dicc$etiqueta[dicc$variable == "area"]
jornadas <- dicc$etiqueta[dicc$variable == "jornada"]
y <- datos$atraso_alto
n <- length(y)

# Matriz de diseño con indicadoras (la categoría 0 es la referencia)
D_area <- outer(datos$area, seq_len(length(areas) - 1), "==") * 1
D_jornada <- outer(datos$jornada, seq_len(length(jornadas) - 1), "==") * 1
X <- cbind(1, datos$mujer, datos$edad_ingreso, D_area, D_jornada)
colnames(X) <- c("intercepto", "mujer", "edad_ingreso",
                 paste0("area_", areas[-1]), paste0("jornada_", jornadas[-1]))
k <- ncol(X)

inicio <- Sys.time()
beta <- numeric(k)
cambio <- 1
iteraciones <- 0
while (cambio > 1e-10 && iteraciones < 50) {
  iteraciones <- iteraciones + 1
  eta <- drop(X %*% beta)
  p <- 1 / (1 + exp(-eta))
  w <- p * (1 - p)
  log_vero <- sum(y * eta - log1p(exp(eta)))
  H <- crossprod(X, X * w)                    # X' W X sin formar W
  U <- chol(H)                                # H = U' U, U triangular superior
  paso <- backsolve(U, forwardsolve(t(U), crossprod(X, y - p)))
  beta <- beta + drop(paso)
  cambio <- max(abs(paso))
  cat(sprintf("  iteracion %2d   log-verosimilitud %14.4f   cambio max %.2e\n",
              iteraciones, log_vero, cambio))
}
ee <- sqrt(diag(chol2inv(U)))
segundos <- as.numeric(difftime(Sys.time(), inicio, units = "secs"))

z <- qnorm(0.975)
tabla <- data.frame(variable = colnames(X), coef = beta, ee = ee, or = exp(beta),
                    or_inf = exp(beta - z * ee), or_sup = exp(beta + z * ee),
                    iteraciones = iteraciones, segundos = segundos)
write.csv(tabla, file.path("resultados", "logistica_r.csv"), row.names = FALSE,
          fileEncoding = "UTF-8")

cat(sprintf("\nRegresion logistica por Newton-Raphson en R  (n = %d, %d iteraciones, %.2f s)\n",
            n, iteraciones, segundos))
cat(sprintf("%-36s %10s %9s %8s %19s\n", "Variable", "Coef", "EE", "OR", "IC 95 % OR"))
for (j in 2:k) {
  cat(sprintf("%-36s %10.4f %9.4f %8.3f   [%6.3f; %6.3f]\n", tabla$variable[j],
              tabla$coef[j], tabla$ee[j], tabla$or[j], tabla$or_inf[j], tabla$or_sup[j]))
}
cat("Guardado: resultados/logistica_r.csv\n")

# Referencia: glm con familia binomial
inicio <- Sys.time()
ref <- glm.fit(X, y, family = binomial(), control = glm.control(epsilon = 1e-14, maxit = 50))
dif <- max(abs(ref$coefficients - beta))
cat(sprintf("\nReferencia glm (%.2f s, %d iteraciones):  mayor diferencia en coeficientes %.2e\n",
            as.numeric(difftime(Sys.time(), inicio, units = "secs")), ref$iter, dif))