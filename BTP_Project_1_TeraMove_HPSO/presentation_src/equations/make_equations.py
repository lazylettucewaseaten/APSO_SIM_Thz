"""Typesets the deck's equations in the template navy as transparent 600-dpi PNGs.

    cd presentation_src/equations && python3 make_equations.py
"""
import subprocess

EQ = {
    'eq_pathloss': r'PL_{\mathrm{LoS}}(u,a)=20\log_{10}\!\left(\frac{4\pi f\,d_{u,a}}{c}\right)+4.343\,k(f)\,d_{u,a}+\sum_{w\in\mathcal{W}_{u,a}}L_w',
    'eq_raypath': r'z(c)=z_u+\frac{d^{2D}_{u,c}}{d^{2D}_{u,a}}\,(z_a-z_u)',
    'eq_blockage': r'L_{\mathrm{dynamic}}=L_h\Bigl[1-\prod_{c\in\mathcal{C}_{u,a}}\bigl(1-D_h(c)\,\mathbb{I}_c\bigr)\Bigr]',
    'eq_gain': r'G_{\mathrm{tx}}(\Delta\phi)=\begin{cases}G_{\max}, & \text{if } \Delta\phi\le \frac{\theta_{\mathrm{HPBW}}}{2}\\[2pt] G_{\min}, & \text{otherwise}\end{cases}',
    'eq_rxpower': r'P^{(u,a)}_{\mathrm{rx}}=10^{\left(P_{\mathrm{tx}}+G_{\mathrm{tx}}(\Delta\phi)+G_{\mathrm{rx}}-PL_{\mathrm{LoS}}-L_{\mathrm{dynamic}}-30\right)/10}',
    'eq_milp_obj': r'\min\sum_{a\in\mathcal{A}}W_a',
    'eq_milp_assoc': r'\begin{gathered}\sum_{a\in\mathcal{A}}Y_{u,a}=1,\quad\forall u\in\mathcal{U}\\ Y_{u,a}\le W_a,\quad\forall u\in\mathcal{U},\,\forall a\in\mathcal{A}\end{gathered}',
    'eq_milp_cov': r'\sum_{u\in\mathcal{U}}\sum_{a\in\mathcal{A}}Y_{u,a}\ge\eta\,|\mathcal{U}|',
    'eq_milp_sinr': r'P^{(u,a)}_{\mathrm{rx}}+\mathrm{Inf}\cdot(1-Y_{u,a})\ge\mathrm{SINR}_{\mathrm{th}}\cdot\Bigl(N_0+\sum_{\substack{b\in\mathcal{A}\\ b\ne a}}P^{(u,b)}_{\mathrm{rx}}W_b\Bigr),\quad\forall u\in\mathcal{U},a\in\mathcal{A}',
    'eq_density': r'D_h(c)=\min\!\left(1,\ \frac{N_{\mathrm{dyn}}(c)}{N_{\max}}\right)',
    'eq_fitness': r'F=w_c\cdot R_{\mathrm{cell}}+w_d\cdot R_{\mathrm{density}}+B-\beta\cdot M-\gamma\cdot C_p',
    'eq_move': r'M=\frac{1}{n\sqrt{L^2+W^2+H^2}}\sum_{i=1}^{n}\bigl\|r_i-r_i^{\mathrm{prev}}\bigr\|',
    'eq_cluster': r'C_p=\frac{1}{n(n-1)}\sum_{i=1}^{n}\sum_{\substack{j=1\\ j\ne i}}^{n}\max\!\left(0,\ 1-\frac{\|r_i-r_j\|}{d_{\min}}\right)',
    'eq_hungarian': r"\sigma^{*}=\arg\min_{\sigma}\sum_{i=1}^{n}\bigl\|r_i-r'_{\sigma(i)}\bigr\|",
}
HEAD = (r'\documentclass[border=4pt]{standalone}\usepackage{amsmath,amssymb,bbm}\usepackage{newtxtext}'
        r'\usepackage{newtxmath}\usepackage{xcolor}\definecolor{navy}{HTML}{303870}\let\mathbb\mathbbm'
        r'\begin{document}\color{navy}$\displaystyle ')

for k, v in EQ.items():
    open(k + '.tex', 'w').write(HEAD + v + r'$\end{document}')
    r = subprocess.run(['pdflatex', '-interaction=nonstopmode', k + '.tex'], capture_output=True, text=True)
    if r.returncode:
        print('FAIL', k, [l for l in r.stdout.splitlines() if l.startswith('!')][:3])
        continue
    subprocess.run(['pdftocairo', '-png', '-r', '600', '-transp', '-singlefile', k + '.pdf', k], check=True)
    print('ok', k)
