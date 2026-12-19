function logistica()
% LOGISTICA  Regresión logística por Newton-Raphson (IRLS) desde cero.
%
% Autor: Jorge Álvarez Ossandón
%
% Modelo: P(atraso alto) en función de sexo, edad de ingreso, área de
% conocimiento y jornada (16 parámetros). Categorías de referencia: hombre,
% Administración y Comercio, A Distancia.
%
% Cada iteración resuelve (X' W X) d = X' (y - pi), con W = diag(pi (1 - pi)),
% en forma matricial y con la descomposición de Cholesky (chol). Se detiene
% cuando el mayor cambio en los coeficientes es menor que 1e-10.
% Los errores estándar salen de la diagonal de (X' W X)^(-1).
%
% Corre igual en MATLAB y en GNU Octave. Desde la carpeta del proyecto:
%   octave-cli --eval "addpath('matlab'); logistica"

    datos = dlmread(fullfile('datos', 'atraso_titulacion.csv'), ',', 1, 0);
    y = datos(:, 2);
    area = datos(:, 4);
    jornada = datos(:, 5);
    n = numel(y);
    [areas, jornadas] = leer_diccionario(fullfile('datos', 'diccionario.csv'));

    % Matriz de diseño con indicadoras (la categoría 0 es la referencia)
    D_area = double(area == 1:numel(areas) - 1);
    D_jornada = double(jornada == 1:numel(jornadas) - 1);
    X = [ones(n, 1), datos(:, 3), datos(:, 6), D_area, D_jornada];
    nombres = [{'intercepto', 'mujer', 'edad_ingreso'}, ...
               strcat('area_', areas(2:end)), strcat('jornada_', jornadas(2:end))];
    k = size(X, 2);

    tic;
    beta = zeros(k, 1);
    cambio = 1;
    iteraciones = 0;
    while cambio > 1e-10 && iteraciones < 50
        iteraciones = iteraciones + 1;
        eta = X * beta;
        p = 1 ./ (1 + exp(-eta));
        w = p .* (1 - p);
        log_vero = sum(y .* eta - log1p(exp(eta)));
        H = X' * (X .* w);                  % X' W X sin formar W
        L = chol(H, 'lower');
        paso = L' \ (L \ (X' * (y - p)));
        beta = beta + paso;
        cambio = max(abs(paso));
        fprintf('  iteracion %2d   log-verosimilitud %14.4f   cambio max %.2e\n', ...
                iteraciones, log_vero, cambio);
    end
    ee = sqrt(diag(L' \ (L \ eye(k))));
    t = toc;

    z = -sqrt(2) * erfcinv(2 * 0.975);
    lo = exp(beta - z * ee);
    hi = exp(beta + z * ee);

    f = fopen(fullfile('resultados', 'logistica_matlab.csv'), 'w');
    fprintf(f, 'variable,coef,ee,or,or_inf,or_sup,iteraciones,segundos\n');
    fprintf('\nRegresion logistica por Newton-Raphson en MATLAB/Octave  (n = %d, %d iteraciones, %.2f s)\n', ...
            n, iteraciones, t);
    fprintf('%-36s %10s %9s %8s %19s\n', 'Variable', 'Coef', 'EE', 'OR', 'IC 95 % OR');
    for j = 1:k
        fprintf(f, '"%s",%.8f,%.8f,%.6f,%.6f,%.6f,%d,%.3f\n', nombres{j}, beta(j), ee(j), ...
                exp(beta(j)), lo(j), hi(j), iteraciones, t);
        if j > 1
            fprintf('%-36s %10.4f %9.4f %8.3f   [%6.3f; %6.3f]\n', nombres{j}, beta(j), ...
                    ee(j), exp(beta(j)), lo(j), hi(j));
        end
    end
    fclose(f);
    fprintf('Guardado: resultados/logistica_matlab.csv\n');
end


function [areas, jornadas] = leer_diccionario(ruta)
% Etiquetas de área y jornada, en el orden de sus códigos
    texto = fileread(ruta);
    lineas = regexp(texto, '\r?\n', 'split');
    areas = {};
    jornadas = {};
    for i = 2:numel(lineas)
        partes = strsplit(lineas{i}, ',');
        if numel(partes) < 3
            continue
        end
        if strcmp(partes{1}, 'area')
            areas{end + 1} = partes{3};
        elseif strcmp(partes{1}, 'jornada')
            jornadas{end + 1} = partes{3};
        end
    end
end