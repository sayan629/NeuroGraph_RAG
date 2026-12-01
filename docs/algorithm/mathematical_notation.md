# Mathematical notation

| Symbol | Domain and meaning |
|---|---|
| $q,D,P,d(\cdot)$ | Query string, finite document and passage sets, and passage-to-document map |
| $G=(N,R)$ | Directed graph with finite entities $N$ and relation records $R$ |
| $r,i,u,\ell,v,\kappa,Z_r,\xi$ | Edge record, ID, subject, predicate, object, qualifiers, pointer set, optional extraction score |
| $z,p,o_0,o_1,\nu$ | Source pointer, original passage, half-open character bounds and snapshot revision |
| $B,B_t,m,T,t$ | Initial and available nonnegative resource vectors of dimension $m$, integer round cap and attempted rounds |
| $\preceq,\bar c,c_t$ | Componentwise ordering, enforceable reservation, actual nonnegative debit in corresponding units |
| $\theta,s_t$ | Frozen run configuration, observed controller state |
| $E_t,G_t,V_t,C_t$ | Evidence, candidate graph, verification log and derived evidence features |
| $x_t,H_t,F_t,L_t,Y_t,\omega_t$ | Complexity features, candidate plans, frontier, attempt history, draft state and scope/failure metadata |
| $V(r,z),v^+,v^-,v^0,u_v$ | Four bounded support, contradiction, insufficiency and uncertainty scores. $V_t$ stores their stateful judgments. |
| $\phi(r),\eta_+,\eta_-,\eta_0,\eta_u$ | Canonical edge hypothesis and verdict thresholds in $(0,1]$ |
| $h,J(h),j,w,\mathcal W_t$ | Plan, nonempty mandatory obligations, obligation index, coherent witness, bounded evaluated witness set |
| $p_j(w),I_j(w)$ | Unit-range hop score and binary supported indicator |
| $M(w),K(w),L(w),D_s(w),R_d(w),X(w),U(w),S$ | Unit-range minimum hop support, coverage, relevance, diversity, redundancy, conflict rate, uncertainty, and overall sufficiency |
| $N_{\rm bad}(w),J_{\rm conflict}(w),\tau_S,\tau_U$ | Nonnegative unsupported edge and unresolved contradiction counts, and unit-interval stop thresholds |
| $a,a_t,\mathcal F(s),\pi(a\mid s)$ | Action, selected action, feasible nonterminal set, and policy distribution over actions |
| $\widehat g,\widehat c_{\rm norm}$ | Unit-range progress proxy and nonnegative dimensionless cost proxy |
| $A^\star,Y_{\rm ok},J_{\rm cite},P_f$ | Independent binary labels for answerability, correctness, complete valid citations and unsupported/contradicted output |
| $u$ in the objective | Terminal utility, dimensionless. The edge-record $u$ denotes a subject entity only in the provenance model. |
| $b_i^{\rm ref},\rho_i,\tilde c_t,\lambda_f,\lambda_m,\lambda_c$ | Positive reference scale in resource units, unit-sum nonnegative cost weights, dimensionless debit and dimensionless utility coefficients |
| $\delta$ | Positive noninferiority margin in answer-F1 units |
| $M,d,n,e$ in work bounds | Passage count, embedding dimension, graph node and edge counts. These scalars differ from functions $M(w)$ and $d(p)$. |
| $k,k_t,U_d,\mathcal Q,\mathrm{df}$ | Top list size, active passage count, matched passage count, distinct query terms, and postings frequency |
| $n_t,e_t,r_t,f,z$ in work bounds | Visited nodes, inspected edges, selected relations, frontier capacity, maximum pointers per relation. The last is a count in work bounds. |
| $v_t,L_v,L_r,C_{\rm enc},C_{\rm ver},C_{\rm rank}$ | Verification call count, verifier and reranker input token limits and respective encoding, verification and ranking work functions |
| $J_t,W_t,H,C,b,A_t$ | Enumeration work, witness cap, mandatory hop cap, spans per witness, candidates per hop and enumerated actions |

Counts are integers unless indicated. Report resource units separately, such as backend requests, tokens, edge visits or elapsed milliseconds. All scores entering products and gates are unitless. An uncalibrated unit-range score has no probability interpretation.
