function jackknife()
% JACKKNIFE  Jackknife por institución desde cero, vectorizado.
%
% Autor: Jorge Álvarez Ossandón
%
% Estadístico: brecha hombre - mujer en el atraso (semestres).
% Se excluye una universidad a la vez (G = 55) y se recalcula la brecha.
% Las sumas por universidad se acumulan con accumarray, así todas las
% exclusiones salen de restas vectoriales, sin recorrer los datos 55 veces.
% El error estándar jackknife se compara con el de Welch, que supone
% titulados independientes.
%
% Corre igual en MATLAB y en GNU Octave. Desde la carpeta del proyecto:
%   octave-cli --eval "addpath('matlab'); jackknife"

    datos = dlmread(fullfile('datos', 'atraso_titulacion.csv'), ',', 1, 0);
    atraso = datos(:, 1);
    mujer = datos(:, 3) == 1;
    [~, ~, grupo] = unique(datos(:, 7));    % universidad, recodificada 1..G
    tic;

    % Sumas y conteos por universidad
    s_h = accumarray(grupo, atraso .* ~mujer);
    s_m = accumarray(grupo, atraso .* mujer);
    n_h = accumarray(grupo, double(~mujer));
    n_m = accumarray(grupo, double(mujer));
    G = numel(s_h);

    brecha = sum(s_h) / sum(n_h) - sum(s_m) / sum(n_m);

    % Brecha sin cada universidad
    sin_una = (sum(s_h) - s_h) ./ (sum(n_h) - n_h) - (sum(s_m) - s_m) ./ (sum(n_m) - n_m);

    % Error estándar jackknife y de Welch
    ee_jack = sqrt((G - 1) / G * sum((sin_una - mean(sin_una)) .^ 2));
    ee_welch = sqrt(var(atraso(~mujer)) / sum(~mujer) + var(atraso(mujer)) / sum(mujer));
    t = toc;

    f = fopen(fullfile('resultados', 'jackknife_matlab.csv'), 'w');
    fprintf(f, 'estadistico,estimado,ee_jackknife,ee_welch,razon,minimo_sin_una,maximo_sin_una,segundos\n');
    fprintf(f, 'brecha_hombre_mujer,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.4f\n', ...
            brecha, ee_jack, ee_welch, ee_jack / ee_welch, min(sin_una), max(sin_una), t);
    fclose(f);

    fprintf('Jackknife por institucion en MATLAB/Octave  (G = %d universidades, %.4f s)\n', G, t);
    fprintf('Brecha hombre-mujer:       %.3f\n', brecha);
    fprintf('EE jackknife:              %.4f\n', ee_jack);
    fprintf('EE Welch:                  %.4f\n', ee_welch);
    fprintf('Razon jackknife / Welch:   %.2f\n', ee_jack / ee_welch);
    fprintf('Brecha sin una univ.:      entre %.3f y %.3f\n', min(sin_una), max(sin_una));
    fprintf('Guardado: resultados/jackknife_matlab.csv\n');
end