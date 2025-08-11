# import streamlit as st
# import pandas as pd
# import numpy as np
# import os
# import subprocess
# from scipy import stats
# import matplotlib.pyplot as plt
# import seaborn as sns
# from datetime import datetime
# from typing import List

# st.set_page_config(page_title="AutoStatAgent", layout="wide")

# # ------------------- Helpers -------------------

# def load_dataset(uploaded_file, file_type):
#     if uploaded_file is None:
#         return None
#     try:
#         if file_type == 'csv':
#             return pd.read_csv(uploaded_file)
#         elif file_type == 'excel':
#             return pd.read_excel(uploaded_file)
#         elif file_type == 'json':
#             return pd.read_json(uploaded_file)
#         else:
#             return pd.read_csv(uploaded_file)
#     except Exception as e:
#         st.error(f"Error loading file: {e}")
#         return None

# def random_sample_dataset():
#     np.random.seed(42)
#     n = 200
#     age = np.random.randint(18, 80, n)
#     income = (age * np.random.normal(800, 200, n)) + np.random.normal(20000,5000,n)
#     gender = np.random.choice(['Male','Female'], n)
#     group = np.random.choice(['A','B','C'], n)
#     purchase = np.random.choice([0,1], n, p=[0.6,0.4])
#     return pd.DataFrame({
#         'age': age,
#         'income': income,
#         'gender': gender,
#         'group': group,
#         'purchase': purchase
#     })

# def profile_dataframe(df):
#     return {
#         'n_rows': df.shape[0],
#         'n_cols': df.shape[1],
#         'missing': df.isna().sum().to_dict(),
#         'numeric': df.select_dtypes(include=[np.number]).columns.tolist(),
#         'categorical': df.select_dtypes(exclude=[np.number]).columns.tolist()
#     }

# def generate_auto_questions(df, n=6):
#     questions = []
#     numeric = df.select_dtypes(include=[np.number]).columns.tolist()
#     cat = df.select_dtypes(exclude=[np.number]).columns.tolist()
#     if numeric:
#         for col in numeric[:min(len(numeric), 4)]:
#             questions.append(f"What is the average and distribution of {col}?")
#             questions.append(f"Are there outliers in {col}?")
#     if len(numeric) >= 2:
#         questions.append(f"Is there a relationship between {numeric[0]} and {numeric[1]}?")
#     if numeric and cat:
#         questions.append(f"Do different {cat[0]} groups differ in {numeric[0]}?")
#     if len(cat) >= 2:
#         questions.append(f"Is {cat[0]} associated with {cat[1]}?")
#     return questions[:n]

# def answer_question(df, question_text):
#     q = question_text.lower()
#     numeric = df.select_dtypes(include=[np.number]).columns.tolist()
#     cat = df.select_dtypes(exclude=[np.number]).columns.tolist()
#     out = ''
#     try:
#         if 'average' in q or 'mean' in q:
#             for col in numeric:
#                 out += f"{col}: mean={df[col].mean():.3f}, median={df[col].median():.3f}, std={df[col].std():.3f}\n"
#         elif 'relationship' in q:
#             if len(numeric) >= 2:
#                 a, b = numeric[0], numeric[1]
#                 corr = df[a].corr(df[b])
#                 out += f"Pearson correlation between {a} and {b}: r={corr:.3f}\n"
#                 # simple linear fit
#                 try:
#                     coeffs = np.polyfit(df[a].dropna(), df[b].dropna(), 1)
#                     out += f"Linear fit: {b} = {coeffs[0]:.3f}*{a} + {coeffs[1]:.3f}\n"
#                 except Exception:
#                     pass
#         elif 'outlier' in q:
#             for col in numeric:
#                 q1 = df[col].quantile(0.25)
#                 q3 = df[col].quantile(0.75)
#                 iqr = q3 - q1
#                 low = q1 - 1.5 * iqr
#                 high = q3 + 1.5 * iqr
#                 n_out = ((df[col] < low) | (df[col] > high)).sum()
#                 out += f"{col}: {n_out} potential outliers (IQR method)\n"
#         elif 'differ' in q or 'difference' in q:
#             if cat and numeric:
#                 grp = df.groupby(cat[0])[numeric[0]].agg(['mean','std','count'])
#                 out += grp.to_string() + '\n'
#         else:
#             out += "Automatic answer not found — try a simpler/stat-focused question."
#     except Exception as e:
#         out += f"Error while answering: {e}"
#     return out

# def suggest_visualizations(df):
#     suggestions = []
#     numeric = df.select_dtypes(include=[np.number]).columns.tolist()
#     cat = df.select_dtypes(exclude=[np.number]).columns.tolist()
#     # univariate numeric
#     for c in numeric[:5]:
#         suggestions.append({'type':'hist', 'col':c, 'title':f'Histogram of {c}'})
#         suggestions.append({'type':'box', 'col':c, 'title':f'Boxplot of {c}'})
#     # categorical counts
#     for c in cat[:5]:
#         suggestions.append({'type':'count', 'col':c, 'title':f'Countplot of {c}'})
#     # bivariate
#     if len(numeric) >= 2:
#         suggestions.append({'type':'scatter', 'cols':(numeric[0], numeric[1]), 'title':f'Scatter: {numeric[0]} vs {numeric[1]}'})
#     if numeric and cat:
#         suggestions.append({'type':'box_by_cat', 'cols':(cat[0], numeric[0]), 'title':f'{numeric[0]} by {cat[0]}'})
#     return suggestions

# def render_and_save_plot(df, s, save_dir="autostat_plots"):
#     os.makedirs(save_dir, exist_ok=True)
#     fig, ax = plt.subplots()
#     try:
#         if s['type'] == 'hist':
#             sns.histplot(df[s['col']].dropna(), kde=True, ax=ax)
#         elif s['type'] == 'box':
#             sns.boxplot(y=df[s['col']].dropna(), ax=ax)
#         elif s['type'] == 'count':
#             sns.countplot(y=df[s['col']].astype(str), order=df[s['col']].value_counts().index, ax=ax)
#         elif s['type'] == 'scatter':
#             x,y = s['cols']
#             sns.scatterplot(x=df[x], y=df[y], ax=ax)
#             ax.set_xlabel(x); ax.set_ylabel(y)
#         elif s['type'] == 'box_by_cat':
#             cat_col, num_col = s['cols']
#             sns.boxplot(x=df[cat_col].astype(str), y=df[num_col], ax=ax)
#             ax.set_xlabel(cat_col); ax.set_ylabel(num_col)
#         fig.suptitle(s.get('title',''))
#         safe_title = "".join(c if c.isalnum() or c in " _-" else "_" for c in s['title'])
#         fname = os.path.join(save_dir, f"{safe_title}.png")
#         fig.tight_layout()
#         fig.savefig(fname, bbox_inches='tight')
#         plt.close(fig)
#         return fname
#     except Exception as e:
#         plt.close(fig)
#         st.error(f"Plot error: {e}")
#         return None

# # --- Hypothesis tests helpers ---

# def run_ttest(df, numeric_col, group_col, equal_var=False):
#     groups = df[group_col].dropna().unique()
#     if len(groups) != 2:
#         return {'error': 'T-test requires exactly 2 groups.'}
#     g1 = df[df[group_col] == groups[0]][numeric_col].dropna()
#     g2 = df[df[group_col] == groups[1]][numeric_col].dropna()
#     if g1.empty or g2.empty:
#         return {'error': 'One or both groups have no numeric observations.'}
#     stat, p = stats.ttest_ind(g1, g2, equal_var=equal_var)
#     return {'test': 't-test (independent)', 'groups': list(groups), 'stat': float(stat), 'p': float(p)}

# def run_anova(df, numeric_col, group_col):
#     groups = df[group_col].dropna().unique()
#     arrays = [df[df[group_col] == g][numeric_col].dropna() for g in groups]
#     if any(len(a) == 0 for a in arrays):
#         return {'error': 'One or more groups have no numeric observations.'}
#     fstat, p = stats.f_oneway(*arrays)
#     return {'test': 'ANOVA (one-way)', 'groups': list(groups), 'f_stat': float(fstat), 'p': float(p)}

# def run_chi2(df, cat1, cat2):
#     ct = pd.crosstab(df[cat1], df[cat2])
#     if ct.size == 0:
#         return {'error': 'Insufficient data for contingency table.'}
#     chi2, p, dof, expected = stats.chi2_contingency(ct)
#     return {'test': 'Chi-square', 'chi2': float(chi2), 'p': float(p), 'dof': int(dof)}

# # --- LaTeX report generator ---

# def generate_latex_report(profile, q_answers: dict, plot_files: List[str], hypo_results: List[dict], out_tex='autostat_report.tex'):
#     # Simple LaTeX template
#     tpl = r"""\documentclass[11pt]{article}
# \usepackage{graphicx}
# \usepackage{booktabs}
# \usepackage[margin=1in]{geometry}
# \begin{document}
# \title{AutoStatAgent Report}
# \date{Generated on {{ gen_date }}}
# \maketitle

# \section*{Dataset Overview}
# Rows: {{ n_rows }} \\
# Columns: {{ n_cols }} \\

# \subsection*{Missing values}
# \begin{tabular}{lr}
# \toprule
# Variable & Missing \\\midrule
# {% for k,v in missing.items() %}
# {{ k }} & {{ v }} \\
# {% endfor %}
# \bottomrule
# \end{tabular}

# \section*{Questions \& Answers}
# {% for q,a in qas %}
# \subsubsection*{Q: {{ q }}}
# \begin{verbatim}
# {{ a }}
# \end{verbatim}
# {% endfor %}

# \section*{Visualizations}
# {% for pf in plots %}
# \begin{figure}[ht]
# \centering
# \includegraphics[width=0.8\textwidth]{ {{ pf }} }
# \caption{ {{ pf }} }
# \end{figure}
# {% endfor %}

# \section*{Hypothesis Tests}
# {% for res in hypo %}
# \begin{verbatim}
# {{ res }}
# \end{verbatim}
# {% endfor %}

# \end{document}
# """
#     # render using simple replacements (avoid adding jinja dependency)
#     from string import Template as STemplate
#     # quick render: we'll build the LaTeX manually
#     lines = []
#     lines.append(r"\documentclass[11pt]{article}")
#     lines.append(r"\usepackage{graphicx}")
#     lines.append(r"\usepackage{booktabs}")
#     lines.append(r"\usepackage[margin=1in]{geometry}")
#     lines.append(r"\begin{document}")
#     lines.append(r"\title{AutoStatAgent Report}")
#     lines.append(r"\date{Generated on " + datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC') + "}")
#     lines.append(r"\maketitle")
#     lines.append(r"\section*{Dataset Overview}")
#     lines.append(f"Rows: {profile['n_rows']}\\\\")
#     lines.append(f"Columns: {profile['n_cols']}\\\\")
#     lines.append(r"\subsection*{Missing values}")
#     lines.append(r"\begin{tabular}{lr}")
#     lines.append(r"\toprule")
#     lines.append(r"Variable & Missing \\\midrule")
#     for k, v in profile['missing'].items():
#         lines.append(f"{k} & {v} \\\\")
#     lines.append(r"\bottomrule")
#     lines.append(r"\end{tabular}")
#     lines.append(r"\section*{Questions \& Answers}")
#     for q, a in q_answers.items():
#         lines.append(r"\subsubsection*{Q: " + q.replace('_','\_') + "}")
#         lines.append(r"\begin{verbatim}")
#         lines.append(a)
#         lines.append(r"\end{verbatim}")
#     lines.append(r"\section*{Visualizations}")
#     for pf in plot_files:
#         lines.append(r"\begin{figure}[ht]")
#         lines.append(r"\centering")
#         lines.append(r"\includegraphics[width=0.8\textwidth]{" + pf.replace('\\','/') + "}")
#         lines.append(r"\end{figure}")
#     lines.append(r"\section*{Hypothesis Tests}")
#     for res in hypo_results:
#         lines.append(r"\begin{verbatim}")
#         lines.append(str(res))
#         lines.append(r"\end{verbatim}")
#     lines.append(r"\end{document}")

#     with open(out_tex, 'w', encoding='utf-8') as f:
#         f.write("\n".join(lines))
#     return out_tex

# def try_compile_pdf(tex_path):
#     base = os.path.splitext(tex_path)[0]
#     try:
#         # run pdflatex twice to resolve references
#         subprocess.run(['pdflatex', '-interaction=nonstopmode', tex_path], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
#         subprocess.run(['pdflatex', '-interaction=nonstopmode', tex_path], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
#         pdf_path = base + '.pdf'
#         if os.path.exists(pdf_path):
#             return pdf_path
#     except Exception as e:
#         return None
#     return None

# # ------------------- Streamlit UI -------------------

# st.title("AutoStatAgent — EDA, Visualizations, Hypothesis Tests & LaTeX")

# col1, col2 = st.columns([1,2])
# with col1:
#     st.header("1) Data Input")
#     data_choice = st.radio("Choose dataset source:", ['Upload file','Use random demo dataset'])

# # initialize session state containers
# if 'custom_questions' not in st.session_state:
#     st.session_state['custom_questions'] = []
# if 'saved_plot_files' not in st.session_state:
#     st.session_state['saved_plot_files'] = []
# if 'hypo_results' not in st.session_state:
#     st.session_state['hypo_results'] = []

# df = None
# with col2:
#     if data_choice == 'Upload file':
#         uploaded_file = st.file_uploader("Upload CSV / Excel / JSON", type=['csv','xlsx','xls','json'])
#         if uploaded_file:
#             file_type = st.selectbox('File type (helpful):', ['csv','excel','json'])
#             df = load_dataset(uploaded_file, file_type)
#             if df is not None:
#                 st.subheader("Preview")
#                 st.dataframe(df.head(50))
#     else:
#         if st.button("Load Demo Dataset"):
#             df = random_sample_dataset()
#             st.subheader("Preview (Demo Dataset)")
#             st.dataframe(df.head(50))

# # If no dataset loaded yet, stop further UI
# if df is None:
#     st.info("Please upload a dataset or click 'Load Demo Dataset' to continue.")
#     st.stop()

# # Dataset profile
# profile = profile_dataframe(df)
# st.subheader("Dataset Profile")
# st.write(f"Rows: {profile['n_rows']} — Columns: {profile['n_cols']}")
# st.write("Missing values (top 10):")
# st.table(pd.Series(profile['missing']).sort_values(ascending=False).head(10))

# # ---------------- Questions ----------------
# st.header("2) Questions — Auto + Custom")
# auto_qs = generate_auto_questions(df, n=8)
# st.write("Auto-generated questions:")
# for i,q in enumerate(auto_qs,1):
#     st.write(f"{i}. {q}")

# # add custom question
# with st.form("add_question_form", clear_on_submit=True):
#     new_q = st.text_input("Add a custom question (one at a time):")
#     add_q = st.form_submit_button("Add Question")
#     if add_q and new_q:
#         st.session_state['custom_questions'].append(new_q)
#         st.success("Question added.")

# if st.session_state['custom_questions']:
#     st.write("Your custom questions:")
#     for i,q in enumerate(st.session_state['custom_questions'], 1):
#         st.write(f"{i}. {q}")

# # select questions to answer (auto + custom)
# all_questions = auto_qs + st.session_state['custom_questions']
# selected_qs = st.multiselect("Select questions to answer", all_questions, default=all_questions[:3])

# # answer selected questions
# qa_answers = {}
# if selected_qs:
#     st.subheader("Answers")
#     for q in selected_qs:
#         ans = answer_question(df, q)
#         qa_answers[q] = ans
#         st.write("**Q:**", q)
#         st.code(ans)

# # ---------------- Visualization Suggestions & Generation ----------------
# st.header("3) Visualization Suggestions (select then generate)")

# viz_suggestions = suggest_visualizations(df)
# titles = [s['title'] for s in viz_suggestions]
# selected_viz_titles = st.multiselect("Select visualizations to generate", titles)

# if st.button("Generate Selected Visualizations"):
#     generated = []
#     for title in selected_viz_titles:
#         s = next((x for x in viz_suggestions if x['title'] == title), None)
#         if s:
#             st.write("###", s['title'])
#             # render & display and save to file
#             fname = render_and_save_plot(df, s)
#             if fname:
#                 st.image(fname, use_column_width=True)
#                 st.session_state['saved_plot_files'].append(fname)
#                 generated.append(fname)
#     if not generated:
#         st.info("No visualizations generated (maybe selection empty).")

# if st.session_state['saved_plot_files']:
#     st.subheader("Saved plot files")
#     for p in st.session_state['saved_plot_files']:
#         st.write(p)

# # ---------------- Hypothesis Testing (T-test, ANOVA, Chi-square) ----------------
# st.header("4) Hypothesis Testing")
# test_type = st.selectbox("Choose test", ['T-test (two groups)', 'ANOVA (3+ groups)', 'Chi-square (two categorical)'])

# hypo_result_for_report = None

# if test_type == 'T-test (two groups)':
#     if profile['numeric'] and profile['categorical']:
#         num = st.selectbox("Numeric variable (dependent)", profile['numeric'])
#         grp = st.selectbox("Categorical grouping variable (exactly 2 groups required)", profile['categorical'])
#         equal_var = st.checkbox("Assume equal variances (pooled t-test)", value=False)
#         if st.button("Run T-test"):
#             res = run_ttest(df, num, grp, equal_var=equal_var)
#             st.write(res)
#             st.session_state['hypo_results'].append(res)
#             hypo_result_for_report = res
#     else:
#         st.info("Need at least one numeric and one categorical variable in dataset.")

# elif test_type == 'ANOVA (3+ groups)':
#     if profile['numeric'] and profile['categorical']:
#         num = st.selectbox("Numeric variable (dependent) [ANOVA]", profile['numeric'], key='anova_num')
#         grp = st.selectbox("Grouping categorical variable (3+ groups)", profile['categorical'], key='anova_grp')
#         if st.button("Run ANOVA"):
#             res = run_anova(df, num, grp)
#             st.write(res)
#             st.session_state['hypo_results'].append(res)
#             hypo_result_for_report = res
#     else:
#         st.info("Need at least one numeric and one categorical variable in dataset.")

# elif test_type == 'Chi-square (two categorical)':
#     if len(profile['categorical']) >= 2:
#         c1 = st.selectbox("Categorical variable 1", profile['categorical'], key='chi_c1')
#         c2 = st.selectbox("Categorical variable 2", profile['categorical'], key='chi_c2')
#         if st.button("Run Chi-square"):
#             res = run_chi2(df, c1, c2)
#             st.write(res)
#             st.session_state['hypo_results'].append(res)
#             hypo_result_for_report = res
#     else:
#         st.info("Need at least two categorical variables for Chi-square.")

# # show accumulated hypothesis results (session)
# if st.session_state['hypo_results']:
#     st.subheader("Previous Hypothesis Results (this session)")
#     for r in st.session_state['hypo_results'][-8:]:
#         st.write(r)

# # ---------------- LaTeX Report Generation ----------------
# st.header("5) LaTeX Report Generation")

# report_name = st.text_input("Report base filename", value="autostat_report")
# compile_pdf = st.checkbox("Attempt to compile PDF with pdflatex (system must have pdflatex)")

# if st.button("Generate LaTeX (.tex)"):
#     tex_path = f"{report_name}.tex"
#     # collect everything for report
#     plot_files = st.session_state['saved_plot_files']
#     hypo_results_list = st.session_state['hypo_results']
#     tex = generate_latex_report(profile, qa_answers, plot_files, hypo_results_list, out_tex=tex_path)
#     st.success(f"LaTeX file created: {tex_path}")
#     # provide downloads
#     with open(tex_path, "rb") as f:
#         st.download_button("Download .tex", f, file_name=tex_path, mime="text/x-tex")
#     if compile_pdf:
#         st.info("Compiling PDF (this can take a few seconds)...")
#         pdf = try_compile_pdf(tex_path)
#         if pdf:
#             with open(pdf, "rb") as f:
#                 st.download_button("Download PDF", f, file_name=os.path.basename(pdf), mime="application/pdf")
#             st.success("PDF compiled successfully.")
#         else:
#             st.error("PDF compilation failed or pdflatex not available on PATH. You can compile the .tex locally.")

# st.markdown("---")
# st.write("Notes:")
# st.write("- Visualizations are only rendered & saved when you press 'Generate Selected Visualizations'.")
# st.write("- Custom questions you add appear in the questions list and can be answered immediately.")
# st.write("- Hypothesis test results are stored for the session and included in the LaTeX report when generated.")


import streamlit as st
import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt
from scipy import stats
import difflib
import io

st.set_page_config(page_title="AutoStatAgent", layout="wide")

# ----------- Helper functions -----------

def load_dataset(uploaded_file, file_type):
    try:
        if file_type == 'csv':
            return pd.read_csv(uploaded_file)
        elif file_type == 'excel':
            return pd.read_excel(uploaded_file)
        elif file_type == 'json':
            return pd.read_json(uploaded_file)
    except Exception as e:
        st.error(f"Error loading file: {e}")
    return None

def random_sample_dataset():
    np.random.seed(42)
    n = 200
    age = np.random.randint(18, 80, n)
    income = (age * np.random.normal(800, 200, n)) + np.random.normal(20000,5000,n)
    gender = np.random.choice(['Male','Female'], n)
    group = np.random.choice(['A','B','C'], n)
    purchase = np.random.choice([0,1], n, p=[0.6,0.4])
    return pd.DataFrame({'age': age, 'income': income, 'gender': gender, 'group': group, 'purchase': purchase})

def profile_dataframe(df):
    return {
        'n_rows': df.shape[0],
        'n_cols': df.shape[1],
        'missing': df.isna().sum().to_dict(),
        'numeric': df.select_dtypes(include=[np.number]).columns.tolist(),
        'categorical': df.select_dtypes(exclude=[np.number]).columns.tolist()
    }

def generate_auto_questions(df, n=6):
    questions = []
    numeric = df.select_dtypes(include=[np.number]).columns.tolist()
    cat = df.select_dtypes(exclude=[np.number]).columns.tolist()
    if numeric:
        for col in numeric[:min(len(numeric), 4)]:
            questions.append(f"What is the average and distribution of {col}?")
    if len(numeric) >= 2:
        questions.append(f"Is there a relationship between {numeric[0]} and {numeric[1]}?")
    if numeric and cat:
        questions.append(f"Do different {cat[0]} groups differ in {numeric[0]}?")
    return questions[:n]

def answer_question(df, question_text):
    q = question_text.lower()
    numeric = df.select_dtypes(include=[np.number]).columns.tolist()
    cat = df.select_dtypes(exclude=[np.number]).columns.tolist()
    out = ''
    try:
        if 'average' in q or 'mean' in q:
            for col in numeric:
                out += f"{col}: mean={df[col].mean():.3f}, median={df[col].median():.3f}, std={df[col].std():.3f}\n"
        elif 'relationship' in q:
            if len(numeric) >= 2:
                a,b = numeric[0], numeric[1]
                corr = df[a].corr(df[b])
                out += f"Correlation between {a} and {b}: {corr:.3f}\n"
        elif 'differ' in q:
            if cat and numeric:
                grp = df.groupby(cat[0])[numeric[0]].agg(['mean','std','count'])
                out += grp.to_string() + '\n'
        else:
            out += 'Automatic answer not found.'
    except Exception as e:
        out += f'Error: {e}'
    return out

def suggest_visualizations(df):
    suggestions = []
    numeric = df.select_dtypes(include=[np.number]).columns.tolist()
    cat = df.select_dtypes(exclude=[np.number]).columns.tolist()
    for c in numeric[:4]:
        suggestions.append({'type':'hist', 'cols':[c], 'title':f'Histogram of {c}'})
        suggestions.append({'type':'box', 'cols':[c], 'title':f'Boxplot of {c}'})
    for c in cat[:4]:
        suggestions.append({'type':'count', 'cols':[c], 'title':f'Countplot of {c}'})
    if len(numeric) >= 2:
        suggestions.append({'type':'scatter', 'cols':[numeric[0], numeric[1]], 'title':f'Scatter: {numeric[0]} vs {numeric[1]}'})
    if numeric and cat:
        suggestions.append({'type':'box_by_cat','cols':[cat[0], numeric[0]], 'title':f'{numeric[0]} by {cat[0]}'})
    return suggestions

def plot_visualization(df, plot_type, cols):
    fig, ax = plt.subplots()
    try:
        if plot_type == 'hist':
            sns.histplot(df[cols[0]].dropna(), kde=True, ax=ax)
        elif plot_type == 'box':
            sns.boxplot(y=df[cols[0]].dropna(), ax=ax)
        elif plot_type == 'count':
            sns.countplot(y=df[cols[0]].astype(str), order=df[cols[0]].value_counts().index, ax=ax)
        elif plot_type == 'scatter':
            sns.scatterplot(x=df[cols[0]], y=df[cols[1]], ax=ax)
        elif plot_type == 'box_by_cat':
            sns.boxplot(x=df[cols[0]].astype(str), y=df[cols[1]], ax=ax)
        ax.set_title(f"{plot_type.capitalize()} plot of {', '.join(cols)}")
        st.pyplot(fig)
    except Exception as e:
        st.error(f"Plotting error: {e}")

def run_hypothesis_test(df, test_type, var1, var2=None):
    if test_type == "T-test":
        groups = df[var2].dropna().unique()
        if len(groups) == 2:
            g1 = df[df[var2]==groups[0]][var1].dropna()
            g2 = df[df[var2]==groups[1]][var1].dropna()
            stat, p = stats.ttest_ind(g1, g2)
            return f"T-test between {groups[0]} and {groups[1]} for {var1}: stat={stat:.3f}, p={p:.3f}"
        return "T-test requires exactly 2 groups."
    elif test_type == "ANOVA":
        groups = [grp[var1].dropna() for name, grp in df.groupby(var2)]
        if len(groups) >= 3:
            stat, p = stats.f_oneway(*groups)
            return f"ANOVA for {var1} across {var2}: stat={stat:.3f}, p={p:.3f}"
        return "ANOVA requires 3 or more groups."
    elif test_type == "Chi-square":
        table = pd.crosstab(df[var1], df[var2])
        stat, p, dof, expected = stats.chi2_contingency(table)
        return f"Chi-square between {var1} and {var2}: stat={stat:.3f}, p={p:.3f}"
    return "Invalid test type."

def fuzzy_find_columns(columns, query, n=2, cutoff=0.4):
    # columns = list of columns (lowercased)
    # query = full question lowercased string
    words = query.split()
    scores = {col:0 for col in columns}
    for col in columns:
        for w in words:
            s = difflib.SequenceMatcher(None, col, w).ratio()
            if s > cutoff:
                scores[col] += s
    # Sort columns by total similarity score descending
    sorted_cols = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    # Return top n columns with score > 0
    return [col for col, score in sorted_cols if score > 0][:n]

def generate_latex_report(df, profile, questions, answers):
    latex = []
    latex.append(r"\documentclass{article}")
    latex.append(r"\usepackage{booktabs}")
    latex.append(r"\begin{document}")
    latex.append(r"\section*{Dataset Profile}")
    latex.append(f"Rows: {profile['n_rows']} \\\\ Columns: {profile['n_cols']} \\\\")
    latex.append(r"\subsection*{Missing Values}")
    latex.append(r"\begin{tabular}{lr}")
    latex.append(r"\toprule")
    latex.append("Column & Missing \\\\")
    latex.append(r"\midrule")
    for col, miss in profile['missing'].items():
        latex.append(f"{col} & {miss} \\\\")
    latex.append(r"\bottomrule")
    latex.append(r"\end{tabular}")

    latex.append(r"\section*{Questions and Answers}")
    for q in questions:
        ans = answers.get(q, "No answer.")
        latex.append(r"\subsection*{Question}")
        latex.append(q.replace('_','\_'))
        latex.append(r"\subsection*{Answer}")
        # Escape backslashes and special chars for LaTeX
        ans_esc = ans.replace('_','\_').replace('\\','\\textbackslash ')
        ans_esc = ans_esc.replace('&','\&').replace('%','\%').replace('$','\$')
        latex.append(r"\begin{verbatim}")
        latex.append(ans_esc)
        latex.append(r"\end{verbatim}")
    latex.append(r"\end{document}")
    return "\n".join(latex)

# ----------- Streamlit UI -----------

st.title("AutoStatAgent — Automated EDA, Hypothesis Testing & Visualization")

col1, col2 = st.columns([1, 2])
with col1:
    st.header("Data Input")
    data_choice = st.radio("Choose dataset source:", ['Upload file','Use random demo dataset'])

df = None
with col2:
    if data_choice == 'Upload file':
        uploaded_file = st.file_uploader("Upload CSV / Excel / JSON", type=['csv','xlsx','xls','json'])
        if uploaded_file:
            file_type = st.selectbox('File type:', ['csv','excel','json'])
            df = load_dataset(uploaded_file, file_type)
            if df is not None:
                st.subheader('Preview')
                st.dataframe(df.head(50))
    else:
        if 'demo_loaded' not in st.session_state:
            st.session_state.demo_loaded = False
        if st.button("Load Demo Dataset") or st.session_state.demo_loaded:
            if not st.session_state.demo_loaded:
                st.session_state.demo_loaded = True
                df = random_sample_dataset()
            else:
                df = random_sample_dataset()
            st.subheader('Preview (Demo Dataset)')
            st.dataframe(df.head(50))

if df is not None:
    profile = profile_dataframe(df)
    st.subheader('Profile')
    st.write(f"Rows: {profile['n_rows']} — Columns: {profile['n_cols']}")

    # Question Section
    st.header('Questions')
    questions = generate_auto_questions(df, n=8)
    custom_q = st.text_input("Add your own question:")
    if st.button("Add Question") and custom_q:
        if custom_q not in questions:
            questions.append(custom_q)
    selected_qs = st.multiselect('Select questions to answer', questions, default=questions[:3])

    q_answers = {}
    for q in selected_qs:
        ans = answer_question(df, q)
        st.write('**Q:**', q)
        st.code(ans)
        q_answers[q] = ans

    # Visualization Section
    st.header('Visualization Suggestions')
    viz_suggestions = suggest_visualizations(df)
    titles = [s['title'] for s in viz_suggestions]
    selected_titles = st.multiselect("Select visualizations to generate", titles)
    
    for title in selected_titles:
        s = next((x for x in viz_suggestions if x['title'] == title), None)
        if s:
            plot_visualization(df, s['type'], s['cols'])

    st.subheader("Add Your Own Visualization Question")
    user_viz = st.text_input("E.g. 'scatter between age and income', 'histogram of age', 'boxplot of income by gender'")

    if st.button("Generate Visualization from Question") and user_viz.strip():
        q = user_viz.lower()
        numeric_cols = [c.lower() for c in profile['numeric']]
        cat_cols = [c.lower() for c in profile['categorical']]

        if 'hist' in q or 'histogram' in q:
            cols_found = fuzzy_find_columns(numeric_cols, q, n=1)
            if cols_found:
                col_original = next(c for c in profile['numeric'] if c.lower() == cols_found[0])
                plot_visualization(df, 'hist', [col_original])
            else:
                st.error("Numeric column not found for histogram.")

        elif 'scatter' in q:
            cols_found = fuzzy_find_columns(numeric_cols, q, n=2)
            if len(cols_found) == 2:
                cols_original = [next(c for c in profile['numeric'] if c.lower() == col) for col in cols_found]
                plot_visualization(df, 'scatter', cols_original)
            else:
                st.error("Please specify at least two numeric columns for scatterplot.")

        elif 'boxplot' in q or 'box' in q:
            cat_found = fuzzy_find_columns(cat_cols, q, n=1)
            num_found = fuzzy_find_columns(numeric_cols, q, n=1)
            if cat_found and num_found:
                cat_original = next(c for c in profile['categorical'] if c.lower() == cat_found[0])
                num_original = next(c for c in profile['numeric'] if c.lower() == num_found[0])
                plot_visualization(df, 'box_by_cat', [cat_original, num_original])
            else:
                st.error("Please specify one categorical and one numeric column for boxplot.")

        elif 'count' in q:
            cols_found = fuzzy_find_columns(cat_cols, q, n=1)
            if cols_found:
                col_original = next(c for c in profile['categorical'] if c.lower() == cols_found[0])
                plot_visualization(df, 'count', [col_original])
            else:
                st.error("Categorical column not found for countplot.")

        else:
            st.error("Visualization type not recognized or not supported.")

    # Hypothesis Testing Section
    st.header("Hypothesis Testing")
    test_type = st.selectbox("Choose test type", ["T-test", "ANOVA", "Chi-square"])
    vars_numeric = profile['numeric']
    vars_cat = profile['categorical']
    var1 = st.selectbox("Variable 1", vars_numeric + vars_cat)
    var2 = None
    if test_type == "T-test" or test_type == "ANOVA":
        var2 = st.selectbox("Grouping variable (categorical)", vars_cat)
    elif test_type == "Chi-square":
        var2 = st.selectbox("Variable 2 (categorical)", vars_cat)

    if st.button("Run Test"):
        result = run_hypothesis_test(df, test_type, var1, var2)
        st.write(result)

    # Export LaTeX report
    st.header("Export")
    if st.button("Export LaTeX Report"):
        latex_content = generate_latex_report(df, profile, selected_qs, q_answers)
        b = io.BytesIO()
        b.write(latex_content.encode('utf-8'))
        b.seek(0)
        st.download_button("Download LaTeX file", b, file_name="report.tex", mime="application/x-tex")

else:
    st.info("Upload a dataset or load demo dataset to start.")

