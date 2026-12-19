// Regresión logística por Newton-Raphson (IRLS) desde cero.
// Autor: Jorge Álvarez Ossandón
//
// Modelo: P(atraso alto) en función de sexo, edad de ingreso, área de
// conocimiento y jornada (16 parámetros). Categorías de referencia: hombre,
// Administración y Comercio, A Distancia.
//
// Cada iteración resuelve el sistema (X' W X) d = X' (y - pi), con
// W = diag(pi (1 - pi)), por descomposición de Cholesky programada a mano.
// Se detiene cuando el mayor cambio en los coeficientes es menor que 1e-10.
// Los errores estándar salen de la diagonal de (X' W X)^(-1) en la solución.
//
// Compilar y ejecutar desde la carpeta del proyecto:
//   g++ -O2 -std=c++17 -o cpp/logistica.exe cpp/logistica.cpp
//   cpp\logistica.exe
#include <cstdio>

#include "comun.hpp"

using Matriz = std::vector<std::vector<double>>;

// Descomposición de Cholesky A = L L' (A simétrica definida positiva)
Matriz cholesky(const Matriz& A) {
    const std::size_t k = A.size();
    Matriz L(k, std::vector<double>(k, 0.0));
    for (std::size_t i = 0; i < k; ++i) {
        for (std::size_t j = 0; j <= i; ++j) {
            double s = A[i][j];
            for (std::size_t m = 0; m < j; ++m) s -= L[i][m] * L[j][m];
            if (i == j) {
                if (s <= 0.0) throw std::runtime_error("Matriz no definida positiva");
                L[i][i] = std::sqrt(s);
            } else {
                L[i][j] = s / L[j][j];
            }
        }
    }
    return L;
}

// Resuelve L L' x = b por sustitución hacia adelante y hacia atrás
std::vector<double> resolver(const Matriz& L, std::vector<double> b) {
    const std::size_t k = L.size();
    for (std::size_t i = 0; i < k; ++i) {
        for (std::size_t m = 0; m < i; ++m) b[i] -= L[i][m] * b[m];
        b[i] /= L[i][i];
    }
    for (std::size_t i = k; i-- > 0;) {
        for (std::size_t m = i + 1; m < k; ++m) b[i] -= L[m][i] * b[m];
        b[i] /= L[i][i];
    }
    return b;
}

// Etiquetas de área y jornada desde datos/diccionario.csv
std::vector<std::string> etiquetas(const std::string& variable) {
    std::ifstream f("datos/diccionario.csv");
    std::string linea;
    std::getline(f, linea);
    std::vector<std::string> salida;
    while (std::getline(f, linea)) {
        if (!linea.empty() && linea.back() == '\r') linea.pop_back();
        const auto c1 = linea.find(','), c2 = linea.find(',', c1 + 1);
        if (linea.substr(0, c1) == variable) salida.push_back(linea.substr(c2 + 1));
    }
    return salida;
}

int main() {
    const Datos d = leer_datos("datos/atraso_titulacion.csv");
    const std::size_t n = d.n();
    const auto areas = etiquetas("area"), jornadas = etiquetas("jornada");

    // Nombres de columnas de X
    std::vector<std::string> nombres = {"intercepto", "mujer", "edad_ingreso"};
    for (std::size_t a = 1; a < areas.size(); ++a) nombres.push_back("area_" + areas[a]);
    for (std::size_t j = 1; j < jornadas.size(); ++j) nombres.push_back("jornada_" + jornadas[j]);
    const std::size_t k = nombres.size();

    // Matriz de diseño, fila por fila
    Matriz X(n, std::vector<double>(k, 0.0));
    std::vector<double> y(n);
    for (std::size_t i = 0; i < n; ++i) {
        X[i][0] = 1.0;
        X[i][1] = d.mujer[i];
        X[i][2] = d.edad_ingreso[i];
        if (d.area[i] > 0) X[i][2 + d.area[i]] = 1.0;
        if (d.jornada[i] > 0) X[i][2 + (areas.size() - 1) + d.jornada[i]] = 1.0;
        y[i] = d.atraso_alto[i];
    }

    Cronometro reloj;
    std::vector<double> beta(k, 0.0);
    Matriz L;
    int iteraciones = 0;
    double cambio = 1.0, log_vero = 0.0;
    while (cambio > 1e-10 && iteraciones < 50) {
        ++iteraciones;
        Matriz XtWX(k, std::vector<double>(k, 0.0));
        std::vector<double> gradiente(k, 0.0);
        log_vero = 0.0;
        for (std::size_t i = 0; i < n; ++i) {
            double eta = 0.0;
            for (std::size_t j = 0; j < k; ++j) eta += X[i][j] * beta[j];
            const double pi = 1.0 / (1.0 + std::exp(-eta));
            const double w = pi * (1.0 - pi);
            log_vero += y[i] * eta - std::log1p(std::exp(eta));
            for (std::size_t j = 0; j < k; ++j) {
                if (X[i][j] == 0.0) continue;
                gradiente[j] += X[i][j] * (y[i] - pi);
                for (std::size_t m = 0; m <= j; ++m) XtWX[j][m] += w * X[i][j] * X[i][m];
            }
        }
        for (std::size_t j = 0; j < k; ++j)
            for (std::size_t m = j + 1; m < k; ++m) XtWX[j][m] = XtWX[m][j];

        L = cholesky(XtWX);
        const std::vector<double> paso = resolver(L, gradiente);
        cambio = 0.0;
        for (std::size_t j = 0; j < k; ++j) {
            beta[j] += paso[j];
            cambio = std::max(cambio, std::fabs(paso[j]));
        }
        std::printf("  iteracion %2d   log-verosimilitud %14.4f   cambio max %.2e\n",
                    iteraciones, log_vero, cambio);
    }

    // Errores estándar: diagonal de la inversa, columna por columna
    std::vector<double> ee(k);
    for (std::size_t j = 0; j < k; ++j) {
        std::vector<double> e(k, 0.0);
        e[j] = 1.0;
        ee[j] = std::sqrt(resolver(L, e)[j]);
    }
    const double t = reloj.segundos();

    std::FILE* f = std::fopen("resultados/logistica_cpp.csv", "w");
    std::fprintf(f, "variable,coef,ee,or,or_inf,or_sup,iteraciones,segundos\n");
    std::printf("\nRegresion logistica por Newton-Raphson en C++  (n = %zu, %d iteraciones, %.2f s)\n",
                n, iteraciones, t);
    std::printf("%-36s %10s %9s %8s %19s\n", "Variable", "Coef", "EE", "OR", "IC 95 % OR");
    for (std::size_t j = 0; j < k; ++j) {
        const double lo = std::exp(beta[j] - 1.959963984540054 * ee[j]);
        const double hi = std::exp(beta[j] + 1.959963984540054 * ee[j]);
        std::fprintf(f, "\"%s\",%.8f,%.8f,%.6f,%.6f,%.6f,%d,%.3f\n", nombres[j].c_str(), beta[j],
                     ee[j], std::exp(beta[j]), lo, hi, iteraciones, t);
        if (j > 0)
            std::printf("%-36s %10.4f %9.4f %8.3f   [%6.3f; %6.3f]\n", nombres[j].c_str(), beta[j],
                        ee[j], std::exp(beta[j]), lo, hi);
    }
    std::fclose(f);
    std::printf("Guardado: resultados/logistica_cpp.csv\n");
    return 0;
}