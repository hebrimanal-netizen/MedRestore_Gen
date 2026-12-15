"""Version C : DDPM résiduel conditionnel avec contrainte de contours.

Formulation résiduelle identique à Version B :
    r0 = x - y
    r_t = sqrt(alpha_bar_t) * r0 + sqrt(1 - alpha_bar_t) * epsilon
    epsilon_hat = epsilon_theta(r_t, y, t)
    x_hat = y + r_hat_0

La perte combine la MSE de diffusion sur epsilon et une perte de contours
Sobel entre x_hat et la coupe CLEAN de référence.
"""
