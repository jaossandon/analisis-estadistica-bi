// Utilidades comunes para los métodos numéricos en C++.
// Autor: Jorge Álvarez Ossandón
//
// - Lectura del extracto datos/atraso_titulacion.csv
// - Generador aleatorio propio xoshiro256** (Blackman y Vigna, 2018),
//   sembrado con splitmix64, más uniformes, enteros, normales, gamma y Poisson
// - Funciones de la distribución normal estándar (Phi y su inversa)
// - Percentil con interpolación lineal y cronómetro
#pragma once

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

// ───────────────────────────────────────────────────────────── datos ──
struct Datos {
    std::vector<int> atraso, atraso_alto, mujer, area, jornada, edad_ingreso, institucion;
    std::size_t n() const { return atraso.size(); }
};

inline Datos leer_datos(const std::string& ruta) {
    std::ifstream f(ruta);
    if (!f) throw std::runtime_error("No se pudo abrir " + ruta);
    Datos d;
    std::string linea;
    std::getline(f, linea);  // encabezado
    while (std::getline(f, linea)) {
        std::stringstream ss(linea);
        std::string c;
        int v[7];
        for (int k = 0; k < 7; ++k) {
            std::getline(ss, c, ',');
            v[k] = std::stoi(c);
        }
        d.atraso.push_back(v[0]);
        d.atraso_alto.push_back(v[1]);
        d.mujer.push_back(v[2]);
        d.area.push_back(v[3]);
        d.jornada.push_back(v[4]);
        d.edad_ingreso.push_back(v[5]);
        d.institucion.push_back(v[6]);
    }
    return d;
}

// ──────────────────────────────────────────────── generador aleatorio ──
class Xoshiro256 {
public:
    explicit Xoshiro256(std::uint64_t semilla) {
        // splitmix64 expande la semilla a los 256 bits de estado
        for (auto& s : s_) {
            semilla += 0x9E3779B97F4A7C15ULL;
            std::uint64_t z = semilla;
            z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
            z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
            s = z ^ (z >> 31);
        }
    }

    std::uint64_t siguiente() {
        const std::uint64_t resultado = rotl(s_[1] * 5, 7) * 9;
        const std::uint64_t t = s_[1] << 17;
        s_[2] ^= s_[0];
        s_[3] ^= s_[1];
        s_[1] ^= s_[2];
        s_[0] ^= s_[3];
        s_[2] ^= t;
        s_[3] = rotl(s_[3], 45);
        return resultado;
    }

    // Uniforme en [0, 1) con 53 bits de precisión
    double uniforme() { return (siguiente() >> 11) * 0x1.0p-53; }

    // Entero uniforme en {0, ..., m - 1}, sin sesgo (rechazo)
    std::uint64_t entero(std::uint64_t m) {
        const std::uint64_t limite = UINT64_MAX - UINT64_MAX % m;
        std::uint64_t x;
        do { x = siguiente(); } while (x >= limite);
        return x % m;
    }

    // Normal estándar por el método polar de Marsaglia
    double normal() {
        if (hay_reserva_) { hay_reserva_ = false; return reserva_; }
        double u, v, s;
        do {
            u = 2.0 * uniforme() - 1.0;
            v = 2.0 * uniforme() - 1.0;
            s = u * u + v * v;
        } while (s >= 1.0 || s == 0.0);
        const double m = std::sqrt(-2.0 * std::log(s) / s);
        reserva_ = v * m;
        hay_reserva_ = true;
        return u * m;
    }

    // Gamma(forma k, escala theta) por Marsaglia y Tsang (2000)
    double gamma(double k, double theta) {
        if (k < 1.0) {  // aumento de forma: G(k) = G(k + 1) * U^(1/k)
            return gamma(k + 1.0, theta) * std::pow(uniforme(), 1.0 / k);
        }
        const double d = k - 1.0 / 3.0, c = 1.0 / std::sqrt(9.0 * d);
        while (true) {
            double x, v;
            do { x = normal(); v = 1.0 + c * x; } while (v <= 0.0);
            v = v * v * v;
            const double u = uniforme();
            if (u < 1.0 - 0.0331 * x * x * x * x) return d * v * theta;
            if (std::log(u) < 0.5 * x * x + d * (1.0 - v + std::log(v))) return d * v * theta;
        }
    }

    // Poisson(lambda): Knuth para lambda chica, PTRS de Hörmann para lambda grande
    std::int64_t poisson(double lambda) {
        if (lambda < 10.0) {
            const double l = std::exp(-lambda);
            std::int64_t k = 0;
            double p = uniforme();
            while (p > l) { ++k; p *= uniforme(); }
            return k;
        }
        const double slam = std::sqrt(lambda), loglam = std::log(lambda);
        const double b = 0.931 + 2.53 * slam, a = -0.059 + 0.02483 * b;
        const double inv_alpha = 1.1239 + 1.1328 / (b - 3.4), vr = 0.9277 - 3.6224 / (b - 2.0);
        while (true) {
            const double u = uniforme() - 0.5, v = uniforme();
            const double us = 0.5 - std::fabs(u);
            const double k = std::floor((2.0 * a / us + b) * u + lambda + 0.43);
            if (us >= 0.07 && v <= vr) return static_cast<std::int64_t>(k);
            if (k < 0.0 || (us < 0.013 && v > us)) continue;
            if (std::log(v) + std::log(inv_alpha) - std::log(a / (us * us) + b) <=
                -lambda + k * loglam - std::lgamma(k + 1.0))
                return static_cast<std::int64_t>(k);
        }
    }

private:
    static std::uint64_t rotl(std::uint64_t x, int k) { return (x << k) | (x >> (64 - k)); }
    std::uint64_t s_[4];
    double reserva_ = 0.0;
    bool hay_reserva_ = false;
};

// ─────────────────────────────────────────────── normal estándar ──
inline double phi(double z) { return 0.5 * std::erfc(-z / std::sqrt(2.0)); }

// Inversa de Phi: algoritmo de Acklam más un paso de Newton (error < 1e-15)
inline double phi_inv(double p) {
    static const double a[] = {-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02,
                               1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00};
    static const double b[] = {-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02,
                               6.680131188771972e+01, -1.328068155288572e+01};
    static const double c[] = {-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00,
                               -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00};
    static const double d[] = {7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00,
                               3.754408661907416e+00};
    const double bajo = 0.02425;
    double x;
    if (p < bajo) {
        const double q = std::sqrt(-2.0 * std::log(p));
        x = (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0);
    } else if (p <= 1.0 - bajo) {
        const double q = p - 0.5, r = q * q;
        x = (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q /
            (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1.0);
    } else {
        const double q = std::sqrt(-2.0 * std::log(1.0 - p));
        x = -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) /
            ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1.0);
    }
    const double e = phi(x) - p;  // refinamiento de Newton
    return x - e * std::sqrt(2.0 * 3.14159265358979323846) * std::exp(0.5 * x * x);
}

// ───────────────────────────────────────────────────── percentil ──
// Interpolación lineal entre estadísticos de orden (tipo 7 de Hyndman y Fan),
// el mismo criterio que numpy, R y el código de MATLAB/Octave del proyecto.
inline double percentil(std::vector<double> x, double p) {
    std::sort(x.begin(), x.end());
    const double h = (x.size() - 1) * p;
    const std::size_t i = static_cast<std::size_t>(std::floor(h));
    if (i + 1 >= x.size()) return x.back();
    return x[i] + (h - i) * (x[i + 1] - x[i]);
}

// ───────────────────────────────────────────────────── cronómetro ──
class Cronometro {
public:
    Cronometro() : inicio_(std::chrono::steady_clock::now()) {}
    double segundos() const {
        return std::chrono::duration<double>(std::chrono::steady_clock::now() - inicio_).count();
    }
private:
    std::chrono::steady_clock::time_point inicio_;
};