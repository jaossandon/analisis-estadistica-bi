// Bootstrap percentil y BCa desde cero.
// Autor: Jorge Álvarez Ossandón
//
// Estadísticos: media del atraso y brecha hombre - mujer (en semestres).
// B = 10 000 réplicas, remuestreo simple de titulados, semilla 42.
// La aceleración del BCa se obtiene con el jackknife de un caso, que para
// medias tiene forma cerrada y no requiere recalcular nada.
//
// Compilar y ejecutar desde la carpeta del proyecto:
//   g++ -O2 -std=c++17 -o cpp/bootstrap.exe cpp/bootstrap.cpp
//   cpp\bootstrap.exe
#include <cstdio>
#include <iostream>

#include "comun.hpp"

constexpr int B = 10000;
constexpr double ALFA = 0.05;
constexpr std::uint64_t SEMILLA = 42;

struct Intervalos {
    double estimado, ee, perc_inf, perc_sup, bca_inf, bca_sup;
};

// Percentil y BCa a partir de las réplicas y de los valores jackknife
Intervalos intervalos(double estimado, const std::vector<double>& replicas,
                      const std::vector<double>& jack) {
    Intervalos r{};
    r.estimado = estimado;

    double media = 0.0;
    for (double t : replicas) media += t;
    media /= replicas.size();
    double s2 = 0.0;
    for (double t : replicas) s2 += (t - media) * (t - media);
    r.ee = std::sqrt(s2 / (replicas.size() - 1));

    r.perc_inf = percentil(replicas, ALFA / 2);
    r.perc_sup = percentil(replicas, 1 - ALFA / 2);

    // Sesgo z0: proporción de réplicas bajo el estimado
    double menores = 0.0;
    for (double t : replicas) menores += (t < estimado);
    const double z0 = phi_inv(menores / replicas.size());

    // Aceleración a, con el jackknife de un caso
    double jm = 0.0;
    for (double t : jack) jm += t;
    jm /= jack.size();
    double num = 0.0, den = 0.0;
    for (double t : jack) {
        const double u = jm - t;
        num += u * u * u;
        den += u * u;
    }
    const double a = num / (6.0 * std::pow(den, 1.5));

    auto ajustar = [&](double p) {
        const double z = phi_inv(p);
        return phi(z0 + (z0 + z) / (1.0 - a * (z0 + z)));
    };
    r.bca_inf = percentil(replicas, ajustar(ALFA / 2));
    r.bca_sup = percentil(replicas, ajustar(1 - ALFA / 2));
    return r;
}

int main() {
    const Datos d = leer_datos("datos/atraso_titulacion.csv");
    const std::size_t n = d.n();
    Cronometro reloj;

    // Estimados en la muestra completa
    double suma = 0.0, suma_h = 0.0, suma_m = 0.0;
    std::size_t n_h = 0, n_m = 0;
    for (std::size_t i = 0; i < n; ++i) {
        suma += d.atraso[i];
        if (d.mujer[i]) { suma_m += d.atraso[i]; ++n_m; }
        else            { suma_h += d.atraso[i]; ++n_h; }
    }
    const double media = suma / n;
    const double brecha = suma_h / n_h - suma_m / n_m;

    // Réplicas bootstrap
    Xoshiro256 rng(SEMILLA);
    std::vector<double> rep_media(B), rep_brecha(B);
    for (int b = 0; b < B; ++b) {
        double s = 0.0, sh = 0.0, sm = 0.0;
        std::size_t nh = 0, nm = 0;
        for (std::size_t k = 0; k < n; ++k) {
            const std::size_t i = rng.entero(n);
            s += d.atraso[i];
            if (d.mujer[i]) { sm += d.atraso[i]; ++nm; }
            else            { sh += d.atraso[i]; ++nh; }
        }
        rep_media[b] = s / n;
        rep_brecha[b] = sh / nh - sm / nm;
    }

    // Jackknife de un caso, en forma cerrada
    std::vector<double> jack_media(n), jack_brecha(n);
    for (std::size_t i = 0; i < n; ++i) {
        jack_media[i] = (suma - d.atraso[i]) / (n - 1);
        jack_brecha[i] = d.mujer[i]
            ? suma_h / n_h - (suma_m - d.atraso[i]) / (n_m - 1)
            : (suma_h - d.atraso[i]) / (n_h - 1) - suma_m / n_m;
    }

    const Intervalos im = intervalos(media, rep_media, jack_media);
    const Intervalos ib = intervalos(brecha, rep_brecha, jack_brecha);
    const double t = reloj.segundos();

    std::FILE* f = std::fopen("resultados/bootstrap_cpp.csv", "w");
    std::fprintf(f, "estadistico,estimado,ee,perc_inf,perc_sup,bca_inf,bca_sup,segundos\n");
    for (auto [nombre, r] : {std::pair{"media_atraso", im}, std::pair{"brecha_hombre_mujer", ib}})
        std::fprintf(f, "%s,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.3f\n", nombre, r.estimado, r.ee,
                     r.perc_inf, r.perc_sup, r.bca_inf, r.bca_sup, t);
    std::fclose(f);

    std::printf("Bootstrap en C++  (n = %zu, B = %d, %.2f s)\n", n, B, t);
    std::printf("%-22s %9s %9s %21s %21s\n", "Estadistico", "Estimado", "EE", "IC percentil", "IC BCa");
    for (auto [nombre, r] : {std::pair{"Media del atraso", im}, std::pair{"Brecha hombre-mujer", ib}})
        std::printf("%-22s %9.3f %9.4f   [%7.3f; %7.3f]   [%7.3f; %7.3f]\n", nombre, r.estimado,
                    r.ee, r.perc_inf, r.perc_sup, r.bca_inf, r.bca_sup);
    std::printf("Guardado: resultados/bootstrap_cpp.csv\n");
    return 0;
}