"""AutoTech - servidor local (Flask + SQLite)."""
import json, os, re, sqlite3, urllib.request
from functools import wraps
from flask import Flask, g, jsonify, request, send_from_directory, session
from werkzeug.security import check_password_hash, generate_password_hash

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("AUTOTECH_DB", os.path.join(BASE, "autotech.db"))
STATUS = ["Aberta", "Em andamento", "Concluída"]
app = Flask(__name__, static_folder=os.path.join(BASE, "static"))
if os.environ.get("AUTOTECH_ENV") == "production" and not os.environ.get("AUTOTECH_SECRET"):
    raise RuntimeError("AUTOTECH_SECRET é obrigatório quando AUTOTECH_ENV=production.")
app.secret_key = os.environ.get("AUTOTECH_SECRET", "troque-esta-chave")


def init():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    try:
        tables = {r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        )}
        is_new = not tables
        if "schema_version" not in tables and not is_new:
            con.execute("BEGIN IMMEDIATE")
            con.execute("CREATE TABLE schema_version (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            con.execute("INSERT INTO schema_version (version) VALUES (1)")
            con.commit()
        migrations_dir = os.path.join(BASE, "migrations")
        for filename in sorted(os.listdir(migrations_dir)):
            match = re.match(r"^(\d{3})_.*\.sql$", filename)
            if not match:
                continue
            version = int(match.group(1))
            current = (con.execute("SELECT MAX(version) FROM schema_version").fetchone()[0] or 0
                       if con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'").fetchone()
                       else 0)
            if version <= current:
                continue
            script = open(os.path.join(migrations_dir, filename), encoding="utf-8").read()
            con.executescript("BEGIN IMMEDIATE;\n" + script +
                              "\nINSERT INTO schema_version (version) VALUES (%d);\nCOMMIT;" % version)
        if is_new:
            seed = open(os.path.join(BASE, "seed.sql"), encoding="utf-8").read()
            con.executescript("BEGIN IMMEDIATE;\n" + seed +
                              "\nUPDATE Projeto SET data_atualizacao = COALESCE(data_atualizacao, CURRENT_TIMESTAMP);\nCOMMIT;")
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()


def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def fechar(_):
    d = g.pop("db", None)
    if d:
        d.close()


def rows(sql, args=()):
    return [dict(r) for r in db().execute(sql, args).fetchall()]


def auth(f):
    @wraps(f)
    def w(*a, **k):
        if "uid" not in session:
            return jsonify(erro="Faça login."), 401
        return f(*a, **k)
    return w


def autor():
    return db().execute("SELECT nome FROM Usuario WHERE id_usuario=?", (session["uid"],)).fetchone()[0]


@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ---------- autenticação ----------
@app.post("/api/cadastro")
def cadastro():
    d = request.get_json(force=True)
    nome = (d.get("nome") or "").strip()
    email = (d.get("email") or "").strip().lower()
    senha = d.get("senha") or ""
    perfil = d.get("perfil") if d.get("perfil") in ("Cliente", "Profissional") else "Cliente"
    if len(nome) < 2 or not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+$", email) or len(senha) < 6:
        return jsonify(erro="Informe nome, e-mail válido e senha com 6 ou mais caracteres."), 400
    con = db()
    if con.execute("SELECT 1 FROM Usuario WHERE email=?", (email,)).fetchone():
        return jsonify(erro="Este e-mail já está cadastrado."), 409
    if con.execute("SELECT COUNT(*) FROM Usuario").fetchone()[0] == 0:
        perfil = "Admin"  # o primeiro usuário administra o sistema
    cur = con.execute("INSERT INTO Usuario (nome,email,senha_hash,perfil) VALUES (?,?,?,?)",
                      (nome, email, generate_password_hash(senha), perfil))
    con.commit()
    session["uid"] = cur.lastrowid
    return jsonify(ok=True)


@app.post("/api/login")
def login():
    d = request.get_json(force=True)
    u = db().execute("SELECT * FROM Usuario WHERE email=?", ((d.get("email") or "").strip().lower(),)).fetchone()
    if not u or not check_password_hash(u["senha_hash"], d.get("senha") or ""):
        return jsonify(erro="E-mail ou senha incorretos."), 401
    session["uid"] = u["id_usuario"]
    return jsonify(ok=True)


@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(ok=True)


@app.get("/api/eu")
def eu():
    if "uid" not in session:
        return jsonify(logado=False)
    u = rows("SELECT id_usuario,nome,email,perfil FROM Usuario WHERE id_usuario=?", (session["uid"],))
    if not u:
        session.clear()
        return jsonify(logado=False)
    return jsonify(logado=True, **u[0])


@app.get("/api/usuarios")
@auth
def usuarios():
    me = rows("SELECT perfil FROM Usuario WHERE id_usuario=?", (session["uid"],))[0]["perfil"]
    if me != "Admin":
        return jsonify(erro="Somente o administrador vê a lista."), 403
    return jsonify(rows("SELECT id_usuario,nome,email,perfil,data_cadastro FROM Usuario ORDER BY id_usuario"))


# ---------- dados e projetos ----------
@app.get("/api/dados")
@auth
def dados():
    return jsonify(clientes=rows("SELECT * FROM Cliente"), profissionais=rows("SELECT * FROM Profissional"),
                   servicos=rows("SELECT * FROM Servico"), componentes=rows("SELECT * FROM Componente"))


@app.post("/api/clientes")
@auth
def criar_cliente():
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        return jsonify(erro="Envie um objeto JSON válido."), 400
    nome = (d.get("nome") or "").strip()
    telefone = (d.get("telefone") or "").strip()
    if len(nome) < 2 or len(nome) > 100:
        return jsonify(erro="O nome deve ter entre 2 e 100 caracteres."), 400
    if len(telefone) > 30 or (telefone and not re.fullmatch(r"[0-9+().\-\s]+", telefone)):
        return jsonify(erro="Informe um telefone válido com até 30 caracteres."), 400
    cur = db().execute("INSERT INTO Cliente (nome,telefone) VALUES (?,?)", (nome, telefone or None))
    db().commit()
    return jsonify(id_cliente=cur.lastrowid, nome=nome, telefone=telefone or None), 201


def projetos():
    ps = rows("""SELECT p.*, c.nome AS cliente, s.nome AS servico, f.nome AS profissional
                 FROM Projeto p JOIN Cliente c ON p.id_cliente=c.id_cliente
                 JOIN Servico s ON p.id_servico=s.id_servico
                 JOIN Profissional f ON p.id_profissional=f.id_profissional ORDER BY p.id_projeto""")
    for p in ps:
        p["componentes"] = rows("""SELECT k.id_componente, k.nome, k.preco, pc.quantidade FROM ProjetoComponente pc
                                   JOIN Componente k ON pc.id_componente=k.id_componente WHERE pc.id_projeto=?""", (p["id_projeto"],))
        p["custo_estimado"] = sum(k["quantidade"] * k["preco"] for k in p["componentes"])
        p["historico"] = rows("SELECT status,data_hora,autor FROM StatusHistorico WHERE id_projeto=? ORDER BY id_historico", (p["id_projeto"],))
    return ps


@app.get("/api/projetos")
@auth
def listar():
    return jsonify(projetos())


@app.post("/api/projetos")
@auth
def criar():
    d = request.get_json(force=True)
    desc = (d.get("descricao") or "").strip()
    if not desc:
        return jsonify(erro="Descreva o pedido."), 400
    con = db()
    try:
        con.execute("BEGIN IMMEDIATE")
        cur = con.execute("INSERT INTO Projeto (descricao,prioridade,id_cliente,id_servico,id_profissional) VALUES (?,?,?,?,?)",
                          (desc, d.get("prioridade") or "Média", d["id_cliente"], d["id_servico"], d["id_profissional"]))
        pid = cur.lastrowid
        for k in set(d.get("componentes") or []):
            con.execute("INSERT INTO ProjetoComponente (id_projeto,id_componente,quantidade) VALUES (?,?,1)", (pid, k))
            updated = con.execute("UPDATE Componente SET estoque = estoque - 1 WHERE id_componente=? AND estoque >= 1", (k,))
            if updated.rowcount != 1:
                raise ValueError("Estoque insuficiente para um dos componentes.")
        con.execute("UPDATE Projeto SET data_atualizacao=CURRENT_TIMESTAMP WHERE id_projeto=?", (pid,))
        con.execute("INSERT INTO StatusHistorico (id_projeto,status,autor) VALUES (?,?,?)", (pid, "Aberta", autor()))
        con.commit()
    except ValueError as exc:
        con.rollback()
        return jsonify(erro=str(exc)), 409
    except (sqlite3.IntegrityError, KeyError):
        con.rollback()
        return jsonify(erro="Não foi possível criar o projeto. Confira os dados e o estoque."), 400
    return jsonify(id_projeto=pid)


@app.post("/api/projetos/<int:pid>/avancar")
@auth
def avancar(pid):
    con = db()
    p = con.execute("SELECT status FROM Projeto WHERE id_projeto=?", (pid,)).fetchone()
    if not p:
        return jsonify(erro="Projeto não encontrado."), 404
    i = STATUS.index(p["status"])
    if i == 2:
        return jsonify(erro="O projeto já está concluído."), 400
    novo = STATUS[i + 1]
    con.execute("UPDATE Projeto SET status=? WHERE id_projeto=?", (novo, pid))
    con.execute("UPDATE Projeto SET data_atualizacao=CURRENT_TIMESTAMP WHERE id_projeto=?", (pid,))
    con.execute("INSERT INTO StatusHistorico (id_projeto,status,autor) VALUES (?,?,?)", (pid, novo, autor()))
    con.commit()
    return jsonify(status=novo)


@app.post("/api/componentes/<int:cid>/repor")
@auth
def repor_componente(cid):
    me = db().execute("SELECT perfil FROM Usuario WHERE id_usuario=?", (session["uid"],)).fetchone()
    if not me or me["perfil"] not in ("Admin", "Profissional"):
        return jsonify(erro="Somente Admin ou Profissional pode repor estoque."), 403
    d = request.get_json(silent=True)
    quantidade = d.get("quantidade") if isinstance(d, dict) else None
    if not isinstance(quantidade, int) or isinstance(quantidade, bool) or quantidade <= 0:
        return jsonify(erro="A quantidade para reposição deve ser um inteiro maior que zero."), 400
    cur = db().execute("UPDATE Componente SET estoque=estoque+? WHERE id_componente=?", (quantidade, cid))
    if not cur.rowcount:
        db().rollback()
        return jsonify(erro="Componente não encontrado."), 404
    db().commit()
    return jsonify(ok=True, estoque=db().execute("SELECT estoque FROM Componente WHERE id_componente=?", (cid,)).fetchone()[0])


@app.get("/api/admin/backup")
@auth
def backup():
    me = db().execute("SELECT perfil FROM Usuario WHERE id_usuario=?", (session["uid"],)).fetchone()
    if not me or me["perfil"] != "Admin":
        return jsonify(erro="Somente Admin pode baixar o backup."), 403
    data = {}
    tables = db().execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    for (name,) in tables:
        columns = [r["name"] for r in db().execute('PRAGMA table_info("%s")' % name) if r["name"] != "senha_hash"]
        if columns:
            quoted_columns = ",".join('"%s"' % c for c in columns)
            data[name] = rows('SELECT %s FROM "%s"' % (quoted_columns, name))
    return jsonify(data)


# ---------- cérebro: notas, grafo e perguntas ----------
@app.get("/api/notas")
@auth
def notas():
    return jsonify(rows("SELECT * FROM Nota ORDER BY id_nota"))


@app.post("/api/notas")
@auth
def nova_nota():
    d = request.get_json(force=True)
    t, x = (d.get("titulo") or "").strip(), (d.get("texto") or "").strip()
    if not t or not x:
        return jsonify(erro="Informe título e texto."), 400
    db().execute("INSERT INTO Nota (titulo,texto,autor) VALUES (?,?,?)", (t, x, autor()))
    db().commit()
    return jsonify(ok=True)


def entidades():
    e = []
    for t, sql in (("cl", "SELECT id_cliente i,nome FROM Cliente"), ("sv", "SELECT id_servico i,nome FROM Servico"),
                   ("cm", "SELECT id_componente i,nome FROM Componente"), ("pf", "SELECT id_profissional i,nome FROM Profissional")):
        e += [dict(tipo=t, id=r["i"], nome=r["nome"]) for r in rows(sql)]
    return e


def ligacoes(texto, ents):
    out = []
    for m in re.findall(r"\[\[([^\]]+)\]\]", texto or ""):
        out += [x for x in ents if x["nome"].lower() == m.strip().lower()]
    return out


@app.get("/api/grafo")
@auth
def grafo():
    ents, ps, ns = entidades(), projetos(), rows("SELECT * FROM Nota ORDER BY id_nota")
    ar = []
    for p in ps:
        pj = "pj%d" % p["id_projeto"]
        ar += [["cl%d" % p["id_cliente"], pj], ["sv%d" % p["id_servico"], pj]]
        ar += [[pj, "cm%d" % k["id_componente"]] for k in p["componentes"]]
    for n in ns:
        ar += [["nt%d" % n["id_nota"], l["tipo"] + str(l["id"])] for l in ligacoes(n["texto"], ents)]
    col = lambda t, rs, f: [dict(k=t + str(r[f]), n=r["nome"]) for r in rs]
    colunas = [["Clientes", col("cl", rows("SELECT * FROM Cliente"), "id_cliente")],
               ["Serviços", col("sv", rows("SELECT * FROM Servico"), "id_servico")],
               ["Projetos", [dict(k="pj%d" % p["id_projeto"], n="#%d %s" % (p["id_projeto"], p["descricao"])) for p in ps]],
               ["Materiais", col("cm", rows("SELECT * FROM Componente"), "id_componente")],
               ["Notas", [dict(k="nt%d" % n["id_nota"], n=n["titulo"]) for n in ns]]]
    return jsonify(colunas=colunas, arestas=ar)


def ia(prompt):
    """Chama a API da Anthropic se ANTHROPIC_API_KEY estiver definida; senão devolve None."""
    chave = os.environ.get("ANTHROPIC_API_KEY")
    if not chave:
        return None
    corpo = json.dumps({"model": os.environ.get("AUTOTECH_MODELO", "claude-sonnet-5-5"), "max_tokens": 700,
                        "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=corpo, headers={
        "x-api-key": chave, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return json.load(r)["content"][0]["text"].strip()
    except Exception:
        return None


REGRAS = [(r"c[âa]mera|cftv|seguran", 1), (r"luz|ilumin|l[âa]mpada", 2), (r"port[ãa]o|acesso|fechadura", 3),
          (r"rede|wi-?fi|internet|servidor", 4), (r"el[ée]tric|tomada|fia[çc]", 5),
          (r"computador|notebook|formatar", 6), (r"reforma|pintura|reparo", 7), (r"limpeza|faxina", 8)]
MATERIAIS = {1: [1, 5], 2: [3, 2], 3: [4, 2], 4: [5], 5: [2], 6: [5]}


def regra(t):
    t = t.lower()
    sv = next((s for rx, s in REGRAS if re.search(rx, t)), 2)
    return dict(servico=sv, prioridade="Alta" if re.search(r"urgente|parou|queimou", t) else "Média",
                componentes=MATERIAIS.get(sv, []), mensagem="Recebemos seu pedido e enviaremos a proposta em breve.", origem="Regras")


@app.post("/api/analisar")
@auth
def analisar():
    t = (request.get_json(force=True).get("texto") or "").strip()
    sv = rows("SELECT id_servico AS id, nome FROM Servico")
    cm = rows("SELECT id_componente AS id, nome FROM Componente")
    txt = ia('Responda somente com JSON, sem markdown, no formato {"servico":id,"prioridade":"Alta|Média|Baixa",'
             '"componentes":[ids],"mensagem":"resposta curta ao cliente, em português"}. Serviços: %s. Componentes: %s. '
             'Pedido do cliente: %s' % (json.dumps(sv, ensure_ascii=False), json.dumps(cm, ensure_ascii=False), t))
    r = None
    if txt:
        try:
            r = json.loads(re.sub(r"```json|```", "", txt).strip())
            r["origem"] = "IA"
        except Exception:
            r = None
    if not r or r.get("servico") not in [s["id"] for s in sv]:
        r = regra(t)
    r["componentes"] = [k for k in r.get("componentes", []) if k in [c["id"] for c in cm]]
    if r.get("prioridade") not in ("Alta", "Média", "Baixa"):
        r["prioridade"] = "Média"
    return jsonify(r)


@app.post("/api/perguntar")
@auth
def perguntar():
    q = (request.get_json(force=True).get("pergunta") or "").strip()
    ents, ql = entidades(), q.lower()
    hits = {e["tipo"] + str(e["id"]) for e in ents if e["nome"].lower() in ql}
    dest, ctx = set(hits), []
    for p in projetos():
        k = {"cl%d" % p["id_cliente"], "sv%d" % p["id_servico"], "pf%d" % p["id_profissional"]} | {"cm%d" % c["id_componente"] for c in p["componentes"]}
        if k & hits or not hits:
            dest |= {"pj%d" % p["id_projeto"]} | (k - {"pf%d" % p["id_profissional"]})
            ctx.append("Projeto #%d: %s | status %s | prioridade %s | cliente %s | serviço %s | profissional %s | materiais %s | histórico %s" % (
                p["id_projeto"], p["descricao"], p["status"], p["prioridade"], p["cliente"], p["servico"], p["profissional"],
                ", ".join("%dx %s" % (c["quantidade"], c["nome"]) for c in p["componentes"]),
                ", ".join("%s em %s" % (h["status"], h["data_hora"][:10]) for h in p["historico"])))
    for n in rows("SELECT * FROM Nota ORDER BY id_nota"):
        ls = {l["tipo"] + str(l["id"]) for l in ligacoes(n["texto"], ents)}
        if ls & hits or n["titulo"].lower() in ql or not hits:
            dest.add("nt%d" % n["id_nota"])
            ctx.append("Nota (%s): %s" % (n["titulo"], n["texto"]))
    ctx.append("Estoque: " + ", ".join("%s %d" % (c["nome"], c["estoque"]) for c in rows("SELECT * FROM Componente")))
    ctx = ctx[:14]
    resp = ia("Você é o assistente do AutoTech, uma ponte entre clientes e profissionais de qualquer serviço. "
              "Responda em português, de forma curta, usando só o contexto abaixo. Se faltar informação, diga isso.\n"
              "Contexto:\n" + "\n".join(ctx) + "\nPergunta: " + q)
    return jsonify(resposta=resp, contexto=ctx, destaque=sorted(dest))


init()
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))
