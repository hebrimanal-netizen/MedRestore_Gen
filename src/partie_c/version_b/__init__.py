"""Version B : DDPM résiduel conditionnel.

Cible DDPM : le bruit gaussien epsilon, pas le résidu r0.
Résidu observé : r0 = x - y, avec x CLEAN et y DOSE25 ou DOSE10.
Le réseau prédit epsilon_theta(r_t, y, t).
Reconstruction : x_hat = y + r_hat_0.
"""
