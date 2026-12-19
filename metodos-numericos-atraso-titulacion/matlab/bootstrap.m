function bootstrap()
% BOOTSTRAP  Bootstrap percentil y BCa desde cero, vectorizado.
%
% Autor: Jorge Álvarez Ossandón
%
% Estadísticos: media del atraso y brecha hombre - mujer (en semestres).
% B = 10 000 réplicas, remuestreo simple de titulados, semilla 42.
% Las réplicas se generan por bloques de 100 columnas: cada columna es una
% muestra bootstrap completa, y las medias salen de operaciones matriciales.
% La aceleración del BCa se obtiene con el jackknife de un caso, que para
% medias tiene forma cerrada.
%
% Corre igual en MATLAB y en GNU Octave. Desde la carpeta del proyecto:
%   octave-cli --eval "addpath('matlab'); bootstrap"

    B = 10000;
    BLOQUE = 100;
    ALFA = 0.05;
    rng(42);

    datos = dlmread(fullfile('datos', 'atraso_titulacion.csv'), ',', 1, 0);
    atraso = datos(:, 1);
    mujer = datos(:, 3) == 1;
    n = numel(atraso);
    tic;

    % Estimados en la muestra completa
    media = mean(atraso);
    brecha = mean(atraso(~mujer)) - mean(atraso(mujer));

    % Réplicas bootstrap, por bloques
    rep_media = zeros(B, 1);
    rep_brecha = zeros(B, 1);
    for inicio = 1:BLOQUE:B
        cols = inicio:min(inicio + BLOQUE - 1, B);
        idx = randi(n, n, numel(cols));
        x = atraso(idx);
        m = mujer(idx);
        rep_media(cols) = mean(x, 1)';
        rep_brecha(cols) = (sum(x .* ~m, 1) ./ sum(~m, 1) - sum(x .* m, 1) ./ sum(m, 1))';
    end

    % Jackknife de un caso, en forma cerrada
    s_h = sum(atraso(~mujer));  n_h = sum(~mujer);
    s_m = sum(atraso(mujer));   n_m = sum(mujer);
    jack_media = (sum(atraso) - atraso) / (n - 1);
    jack_brecha = zeros(n, 1);
    jack_brecha(~mujer) = (s_h - atraso(~mujer)) / (n_h - 1) - s_m / n_m;
    jack_brecha(mujer) = s_h / n_h - (s_m - atraso(mujer)) / (n_m - 1);

    im = intervalos(media, rep_media, jack_media, ALFA);
    ib = intervalos(brecha, rep_brecha, jack_brecha, ALFA);
    t = toc;

    f = fopen(fullfile('resultados', 'bootstrap_matlab.csv'), 'w');
    fprintf(f, 'estadistico,estimado,ee,perc_inf,perc_sup,bca_inf,bca_sup,segundos\n');
    fprintf(f, 'media_atraso,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.3f\n', im, t);
    fprintf(f, 'brecha_hombre_mujer,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%.3f\n', ib, t);
    fclose(f);

    fprintf('Bootstrap en MATLAB/Octave  (n = %d, B = %d, %.2f s)\n', n, B, t);
    fprintf('%-22s %9s %9s %21s %21s\n', 'Estadistico', 'Estimado', 'EE', 'IC percentil', 'IC BCa');
    fprintf('%-22s %9.3f %9.4f   [%7.3f; %7.3f]   [%7.3f; %7.3f]\n', 'Media del atraso', im);
    fprintf('%-22s %9.3f %9.4f   [%7.3f; %7.3f]   [%7.3f; %7.3f]\n', 'Brecha hombre-mujer', ib);
    fprintf('Guardado: resultados/bootstrap_matlab.csv\n');
end


function r = intervalos(estimado, replicas, jack, alfa)
% Devuelve [estimado, ee, perc_inf, perc_sup, bca_inf, bca_sup]
    ee = std(replicas);
    perc = [percentil(replicas, alfa / 2), percentil(replicas, 1 - alfa / 2)];

    z0 = phi_inv(mean(replicas < estimado));          % sesgo
    u = mean(jack) - jack;
    a = sum(u .^ 3) / (6 * sum(u .^ 2) ^ 1.5);        % aceleración
    z = phi_inv([alfa / 2, 1 - alfa / 2]);
    p = phi(z0 + (z0 + z) ./ (1 - a * (z0 + z)));
    bca = [percentil(replicas, p(1)), percentil(replicas, p(2))];

    r = [estimado, ee, perc, bca];
end


function q = percentil(x, p)
% Interpolación lineal entre estadísticos de orden (tipo 7 de Hyndman y Fan)
    x = sort(x(:));
    h = (numel(x) - 1) * p;
    i = floor(h);
    if i + 1 >= numel(x)
        q = x(end);
    else
        q = x(i + 1) + (h - i) * (x(i + 2) - x(i + 1));
    end
end


function y = phi(z)
% Función de distribución de la normal estándar
    y = 0.5 * erfc(-z / sqrt(2));
end


function z = phi_inv(p)
% Inversa de la función de distribución de la normal estándar
    z = -sqrt(2) * erfcinv(2 * p);
end