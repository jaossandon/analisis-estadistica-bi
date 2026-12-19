function montecarlo()
% MONTECARLO  Monte Carlo de potencia desde cero, vectorizado.
%
% Autor: Jorge Álvarez Ossandón
%
% Pregunta: con cohortes de n titulados, ¿con qué probabilidad la prueba t
% de Welch (alfa = 0,05) detecta la brecha de atraso entre hombres y mujeres?
%
% Modelo de simulación (parámetros del proyecto original):
%   sexo   ~ Bernoulli, P(mujer) = 0,5628
%   atraso ~ binomial negativa por sexo
%            hombres r = 0,6264, p = 0,1354;  mujeres r = 0,6186, p = 0,1743
% Aquí la binomial negativa se genera por inversión de su función de
% distribución acumulada: se tabula la acumulada con gammaln y cada uniforme
% se transforma con interp1(..., 'next'). Así todo el muestreo es vectorial
% y solo usa funciones de MATLAB base.
% R = 10 000 cohortes por tamaño, semilla 42. El valor p de la t de Student
% se obtiene con la beta incompleta regularizada (betainc).
%
% Corre igual en MATLAB y en GNU Octave. Desde la carpeta del proyecto:
%   octave-cli --eval "addpath('matlab'); montecarlo"

    R = 10000;
    ALFA = 0.05;
    P_MUJER = 0.5628;
    tamanos = [50, 100, 200, 500, 1000];
    rng(42);

    [x_h, v_h] = tabla_inversion(0.6264, 0.1354);
    [x_m, v_m] = tabla_inversion(0.6186, 0.1743);

    f = fopen(fullfile('resultados', 'montecarlo_matlab.csv'), 'w');
    fprintf(f, 'n,potencia_pct,ee_mc_pct,segundos\n');
    fprintf('Monte Carlo de potencia en MATLAB/Octave  (R = %d cohortes por tamano)\n', R);
    fprintf('%8s %14s %14s %10s\n', 'n', 'Potencia (%)', 'EE MC (pp)', 'Segundos');
    total = tic;

    for n = tamanos
        reloj = tic;
        mujer = rand(R, n) < P_MUJER;               % una fila por cohorte
        y_h = muestrear(x_h, v_h, rand(R, n));
        y_m = muestrear(x_m, v_m, rand(R, n));
        y = y_h .* ~mujer + y_m .* mujer;

        [m_h, s2_h, n_h] = momentos(y, ~mujer);
        [m_m, s2_m, n_m] = momentos(y, mujer);
        e_h = s2_h ./ n_h;
        e_m = s2_m ./ n_m;
        t = (m_h - m_m) ./ sqrt(e_h + e_m);
        gl = (e_h + e_m) .^ 2 ./ (e_h .^ 2 ./ (n_h - 1) + e_m .^ 2 ./ (n_m - 1));
        p = betainc(gl ./ (gl + t .^ 2), gl / 2, 0.5);

        validas = n_h >= 2 & n_m >= 2;
        pot = mean(p(validas) < ALFA);
        ee = sqrt(pot * (1 - pot) / R);
        seg = toc(reloj);
        fprintf(f, '%d,%.4f,%.4f,%.4f\n', n, 100 * pot, 100 * ee, seg);
        fprintf('%8d %14.2f %14.2f %10.2f\n', n, 100 * pot, 100 * ee, seg);
    end
    fclose(f);
    fprintf('Total: %.2f s\nGuardado: resultados/montecarlo_matlab.csv\n', toc(total));
end


function [x, v] = tabla_inversion(r, p)
% Acumulada de la binomial negativa NB(r, p) en k = 0, 1, ..., hasta 1 - 1e-12
    k = (0:2000)';
    lpmf = gammaln(k + r) - gammaln(r) - gammaln(k + 1) + r * log(p) + k * log(1 - p);
    acum = cumsum(exp(lpmf));
    K = find(acum > 1 - 1e-12, 1);
    x = [0; acum(1:K)];      % se antepone el 0 para que interp1 cubra [0, 1)
    v = [0; k(1:K)];
end


function y = muestrear(x, v, u)
% Inversión: el menor k cuya acumulada supera a u
    y = interp1(x, v, u, 'next');
    y(isnan(y)) = v(end);    % cola más allá de 1 - 1e-12
end


function [m, s2, cuenta] = momentos(y, grupo)
% Media, varianza muestral y tamaño por fila, solo en las celdas del grupo
    cuenta = sum(grupo, 2);
    m = sum(y .* grupo, 2) ./ cuenta;
    s2 = sum(((y - m) .* grupo) .^ 2, 2) ./ (cuenta - 1);
end