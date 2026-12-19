// Monte Carlo de potencia desde cero.
// Autor: Jorge Álvarez Ossandón
//
// Pregunta: con cohortes de n titulados, ¿con qué probabilidad la prueba t
// de Welch (alfa = 0,05) detecta la brecha de atraso entre hombres y mujeres?
//
// Modelo de simulación (parámetros del proyecto original, método de momentos):
//   sexo   ~ Bernoulli, P(mujer) = 0,5628
//   atraso ~ binomial negativa por sexo, generada como mezcla gamma-Poisson:
//            lambda ~ Gamma(r, (1 - p) / p),  Y | lambda ~ Poisson(lambda)
//            hombres r = 0,6264, p = 0,1354;  mujeres r = 0,6186, p = 0,1743
// R = 10 000 cohortes por tamaño, generador propio xoshiro256**, semilla 42.
// La distribución t de Student se evalúa con la función beta incompleta
// regularizada, calculada por fracción continua (algoritmo de Lentz).
//
// Compilar y ejecutar desde la carpeta del proyecto:
//   g++ -O2 -std=c++17 -o cpp/montecarlo.exe cpp/montecarlo.cpp
//   cpp\montecarlo.exe
#include <cstdio>

#include "comun.hpp"

constexpr int R = 10000;
constexpr double ALFA = 0.05;
constexpr double P_MUJER = 0.5628;
constexpr double R_H = 0.6264, P_H = 0.1354;
constexpr double R_M = 0.6186, P_M = 0.1743;
constexpr std::uint64_t SEMILLA = 42;

// Fracción continua de la beta incompleta (Lentz modificado)
double fraccion_beta(double a, double b, double x) {
    const double MINIMO = 1e-300, TOL = 1e-15;
    double c = 1.0, d = 1.0 - (a + b) * x / (a + 1.0);
    if (std::fabs(d) < MINIMO) d = MINIMO;
    d = 1.0 / d;
    double h = d;
    for (int m = 1; m <= 300; ++m) {
        const int m2 = 2 * m;
        double num = m * (b - m) * x / ((a + m2 - 1.0) * (a + m2));
        d = 1.0 + num * d; if (std::fabs(d) < MINIMO) d = MINIMO;
        c = 1.0 + num / c; if (std::fabs(c) < MINIMO) c = MINIMO;
        d = 1.0 / d; h *= d * c;
        num = -(a + m) * (a + b + m) * x / ((a + m2) * (a + m2 + 1.0));
        d = 1.0 + num * d; if (std::fabs(d) < MINIMO) d = MINIMO;
        c = 1.0 + num / c; if (std::fabs(c) < MINIMO) c = MINIMO;
        d = 1.0 / d;
        const double delta = d * c;
        h *= delta;
        if (std::fabs(delta - 1.0) < TOL) break;
    }
    return h;
}

// Beta incompleta regularizada I_x(a, b)
double beta_incompleta(double a, double b, double x) {
    if (x <= 0.0) return 0.0;
    if (x >= 1.0) return 1.0;
    const double ln_frente = std::lgamma(a + b) - std::lgamma(a) - std::lgamma(b) +
                             a * std::log(x) + b * std::log(1.0 - x);
    if (x < (a + 1.0) / (a + b + 2.0))
        return std::exp(ln_frente) * fraccion_beta(a, b, x) / a;
    return 1.0 - std::exp(ln_frente) * fraccion_beta(b, a, 1.0 - x) / b;
}

// Valor p bilateral de la t de Student con gl grados de libertad
double valor_p_t(double t, double gl) {
    return beta_incompleta(gl / 2.0, 0.5, gl / (gl + t * t));
}

// Binomial negativa como mezcla gamma-Poisson
double binomial_negativa(Xoshiro256& rng, double r, double p) {
    return static_cast<double>(rng.poisson(rng.gamma(r, (1.0 - p) / p)));
}

int main() {
    const int tamanos[] = {50, 100, 200, 500, 1000};
    Xoshiro256 rng(SEMILLA);
    Cronometro reloj_total;

    std::FILE* f = std::fopen("resultados/montecarlo_cpp.csv", "w");
    std::fprintf(f, "n,potencia_pct,ee_mc_pct,segundos\n");
    std::printf("Monte Carlo de potencia en C++  (R = %d cohortes por tamano)\n", R);
    std::printf("%8s %14s %14s %10s\n", "n", "Potencia (%)", "EE MC (pp)", "Segundos");

    for (int n : tamanos) {
        Cronometro reloj;
        int rechazos = 0;
        for (int k = 0; k < R; ++k) {
            double s_h = 0, q_h = 0, s_m = 0, q_m = 0;
            int n_h = 0, n_m = 0;
            for (int i = 0; i < n; ++i) {
                if (rng.uniforme() < P_MUJER) {
                    const double y = binomial_negativa(rng, R_M, P_M);
                    s_m += y; q_m += y * y; ++n_m;
                } else {
                    const double y = binomial_negativa(rng, R_H, P_H);
                    s_h += y; q_h += y * y; ++n_h;
                }
            }
            if (n_h < 2 || n_m < 2) continue;
            const double m_h = s_h / n_h, m_m = s_m / n_m;
            const double v_h = (q_h - n_h * m_h * m_h) / (n_h - 1) / n_h;
            const double v_m = (q_m - n_m * m_m * m_m) / (n_m - 1) / n_m;
            const double t = (m_h - m_m) / std::sqrt(v_h + v_m);
            // Grados de libertad de Welch-Satterthwaite
            const double gl = (v_h + v_m) * (v_h + v_m) /
                              (v_h * v_h / (n_h - 1) + v_m * v_m / (n_m - 1));
            rechazos += valor_p_t(t, gl) < ALFA;
        }
        const double pot = static_cast<double>(rechazos) / R;
        const double ee = std::sqrt(pot * (1.0 - pot) / R);
        const double seg = reloj.segundos();
        std::fprintf(f, "%d,%.4f,%.4f,%.4f\n", n, 100 * pot, 100 * ee, seg);
        std::printf("%8d %14.2f %14.2f %10.2f\n", n, 100 * pot, 100 * ee, seg);
    }
    std::fclose(f);
    std::printf("Total: %.2f s\nGuardado: resultados/montecarlo_cpp.csv\n", reloj_total.segundos());
    return 0;
}