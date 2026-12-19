// Jackknife por institución desde cero.
// Autor: Jorge Álvarez Ossandón
//
// Estadístico: brecha hombre - mujer en el atraso (semestres).
// Se excluye una universidad a la vez (G = 55) y se recalcula la brecha.
// Las sumas por universidad se acumulan una sola vez, así cada exclusión
// cuesta una resta y no un recorrido completo de los datos.
// El error estándar jackknife se compara con el de Welch, que supone
// titulados independientes.
//
// Compilar y ejecutar desde la carpeta del proyecto:
//   g++ -O2 -std=c++17 -o cpp/jackknife.exe cpp/jackknife.cpp
//   cpp\jackknife.exe
#include <cstdio>
#include <map>

#include "comun.hpp"

struct Sumas {
    double s_h = 0, s_m = 0;
    long n_h = 0, n_m = 0;
};

int main() {
    const Datos d = leer_datos("datos/atraso_titulacion.csv");
    const std::size_t n = d.n();
    Cronometro reloj;

    // Sumas por universidad y totales
    std::map<int, Sumas> por_inst;
    Sumas total;
    double q_h = 0, q_m = 0;  // sumas de cuadrados, para Welch
    for (std::size_t i = 0; i < n; ++i) {
        Sumas& g = por_inst[d.institucion[i]];
        const double x = d.atraso[i];
        if (d.mujer[i]) { g.s_m += x; ++g.n_m; total.s_m += x; ++total.n_m; q_m += x * x; }
        else            { g.s_h += x; ++g.n_h; total.s_h += x; ++total.n_h; q_h += x * x; }
    }
    const double brecha = total.s_h / total.n_h - total.s_m / total.n_m;

    // Brecha sin cada universidad
    const int G = static_cast<int>(por_inst.size());
    std::vector<double> sin_una;
    for (const auto& par : por_inst) {
        const Sumas& g = par.second;
        const double mh = (total.s_h - g.s_h) / (total.n_h - g.n_h);
        const double mm = (total.s_m - g.s_m) / (total.n_m - g.n_m);
        sin_una.push_back(mh - mm);
    }

    // Error estándar jackknife
    double media_jack = 0;
    for (double t : sin_una) media_jack += t;
    media_jack /= G;
    double suma2 = 0;
    for (double t : sin_una) suma2 += (t - media_jack) * (t - media_jack);
    const double ee_jack = std::sqrt((G - 1.0) / G * suma2);

    // Error estándar de Welch
    const double var_h = (q_h - total.s_h * total.s_h / total.n_h) / (total.n_h - 1);
    const double var_m = (q_m - total.s_m * total.s_m / total.n_m) / (total.n_m - 1);
    const double ee_welch = std::sqrt(var_h / total.n_h + var_m / total.n_m);

    const auto [minimo, maximo] = std::minmax_element(sin_una.begin(), sin_una.end());
    const double t = reloj.segundos();

    std::FILE* f = std::fopen("resultados/jackknife_cpp.csv", "w");
    std::fprintf(f, "estadistico,estimado,ee_jackknife,ee_welch,razon,minimo_sin_una,maximo_sin_una,segundos\n");
    std::fprintf(f, "brecha_hombre_mujer,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.4f\n", brecha, ee_jack,
                 ee_welch, ee_jack / ee_welch, *minimo, *maximo, t);
    std::fclose(f);

    std::printf("Jackknife por institucion en C++  (G = %d universidades, %.4f s)\n", G, t);
    std::printf("Brecha hombre-mujer:       %.3f\n", brecha);
    std::printf("EE jackknife:              %.4f\n", ee_jack);
    std::printf("EE Welch:                  %.4f\n", ee_welch);
    std::printf("Razon jackknife / Welch:   %.2f\n", ee_jack / ee_welch);
    std::printf("Brecha sin una univ.:      entre %.3f y %.3f\n", *minimo, *maximo);
    std::printf("Guardado: resultados/jackknife_cpp.csv\n");
    return 0;
}