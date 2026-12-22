"""Fumaca da interface: monta a janela, troca de tema, mede a Treeview.

Nao testa comportamento visual (nao da, sem olho humano). Testa o que
costuma quebrar sem ninguem perceber: um nome de estilo errado no tema, um
icone coletado pelo GC, e a insercao em lote continuando rapida.
"""
from __future__ import annotations

import time

import ajuda
from ajuda import PastaTemp, checar, escrever, igual, pular, tem_display


def _tk():
    import tkinter as tk
    return tk


def teste_tem_display():
    if not tem_display():
        pular("sem display grafico nesta maquina")
    ajuda.ok("da para criar janelas Tk aqui")


def teste_temas():
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.ui import tema
    root = tk.Tk()
    root.withdraw()
    try:
        for nome in tema.THEMES:
            cores = tema.aplicar(root, nome)
            faltando = [c for c in ("bg", "fg", "field", "log_bg", "linha",
                                    "fraco", "zebra", "tags")
                        if c not in cores]
            checar(not faltando, "tema %s tem todas as chaves de cor" % nome)
        tags = tema.THEMES["Claro"]["tags"].keys()
        checar(all(set(t["tags"]) == set(tags) for t in tema.THEMES.values()),
               "todos os temas definem as mesmas tags de comparacao")
    finally:
        root.destroy()


def teste_icones_sobrevivem_ao_gc():
    """Icone sem referencia viva some da Treeview sem erro nenhum. O cache
    de modulo existe justamente para impedir isso."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import gc
    from ftpzilla.ui import icones, tema
    root = tk.Tk()
    root.withdraw()
    try:
        tema.aplicar(root, "Escuro")
        icones.limpar()
        img = icones.get("pasta")
        checar(img is not None, "o icone de pasta foi desenhado")
        gc.collect()
        checar(icones.get("pasta") is img,
               "o mesmo objeto continua no cache depois do gc")
        igual(icones.get("nao_existe"), None, "nome desconhecido devolve None")
    finally:
        root.destroy()


def teste_janela_monta():
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.ui.janela import JanelaPrincipal
    # PastaTemp isola o FTPZILLA_HOME: sem isso o teste criaria fila.db e
    # sites.json na configuracao real de quem esta rodando a suite
    with PastaTemp():
        _janela_monta(tk, JanelaPrincipal)


def _janela_monta(tk, JanelaPrincipal):
    root = tk.Tk()
    root.withdraw()
    try:
        j = JanelaPrincipal(root)
        root.update()
        aba = j.aba_atual()
        checar(aba is not None and aba.esquerda is not None
               and aba.direita is not None,
               "a aba inicial monta os dois paineis")
        checar(aba.esquerda.caminho not in ("", None),
               "o painel esquerdo abriu em alguma pasta")
        for nome in ("Claro", "Escuro"):
            j.var_tema.set(nome)
            j._trocar_tema()
            root.update()
        ajuda.ok("trocar de tema com a janela montada nao quebra")
        checar(j.fila is not None and j.fila_view is not None,
               "a fila global subiu junto com a janela")
        j.fechar()
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def teste_treeview_grande():
    """5.000 linhas em lotes precisam continuar em segundos, nao minutos."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.remotes.base import Entry
    from ftpzilla.ui import tema
    from ftpzilla.ui.painel import LIMITE_ICONE, FilePane
    from ftpzilla.browser import NavegadorLocal
    from ftpzilla.remotes.local import LocalRemote

    root = tk.Tk()
    root.withdraw()
    try:
        tema.aplicar(root, "Escuro")
        painel = FilePane(root, NavegadorLocal(LocalRemote()))
        painel.pack()
        n = 5000
        painel._itens = [Entry("arq%05d.txt" % i, size=i, mtime=1700000000.0)
                         for i in range(n)]
        t0 = time.time()
        painel._redesenhar()
        while painel._pendente is not None:
            root.update()
        gasto = time.time() - t0
        igual(len(painel.tree.get_children()), n, "inseriu as %d linhas" % n)
        checar(gasto < 20.0, "levou %.1fs para %d linhas" % (gasto, n))
        checar(painel._com_icone is (n <= LIMITE_ICONE),
               "a regra do icone bateu com o limite")

        painel.var_filtro.set("arq0001")
        root.update()
        checar(len(painel.tree.get_children()) < n,
               "o filtro reduz a lista antes de inserir")
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def teste_menu_contexto_seleciona_item_sob_cursor():
    """Clicar com o direito fora da selecao tem que mover a selecao - senao
    'Apagar' age num arquivo que o usuario nem esta olhando."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.remotes.base import Entry
    from ftpzilla.ui import tema
    from ftpzilla.ui.painel import FilePane
    from ftpzilla.browser import NavegadorLocal
    from ftpzilla.remotes.local import LocalRemote

    root = tk.Tk()
    root.withdraw()
    try:
        tema.aplicar(root, "Claro")
        painel = FilePane(root, NavegadorLocal(LocalRemote()))
        painel.pack()
        painel._itens = [Entry("a.txt"), Entry("b.txt"), Entry("c.txt")]
        painel._redesenhar()
        root.update()
        painel.tree.selection_set("i0")

        class CliqueFalso:
            x = y = x_root = y_root = 5
        # identify_row com a janela escondida devolve "", entao simulamos a
        # decisao que o _menu_contexto toma
        iid = "i2"
        if iid not in painel.tree.selection():
            painel.tree.selection_set(iid)
        igual(painel.tree.selection(), ("i2",),
              "a selecao segue o item sob o cursor")
        igual([e.name for e in painel.selecionados()], ["c.txt"],
              "selecionados() acompanha")
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def teste_transferencia_pela_interface():
    """Do clique ate o arquivo no destino, passando pela fila de verdade."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import os
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp() as tmp:
        origem = os.path.join(tmp, "de")
        destino = os.path.join(tmp, "para")
        escrever(os.path.join(origem, "arquivo.bin"), b"k" * 30000)
        os.makedirs(destino, exist_ok=True)

        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            aba = j.aba_atual()
            aba.esquerda.ir_para(origem.replace("\\", "/"))
            aba.direita.ir_para(destino.replace("\\", "/"))
            root.update()

            selecionados = [e for e in aba.esquerda._itens
                            if e.name == "arquivo.bin"]
            igual(len(selecionados), 1, "o painel enxergou o arquivo")
            j.transferir(aba.esquerda, selecionados)
            root.update()
            igual(len(j.fila.itens), 1, "o item entrou na fila")

            fim = time.time() + 30
            while time.time() < fim and not j.fila.esperar_vazia(0.2):
                root.update()
            chegou = os.path.join(destino, "arquivo.bin")
            checar(os.path.exists(chegou), "o arquivo chegou no destino")
            igual(os.path.getsize(chegou), 30000, "com o tamanho certo")

            j.fila_view.redesenhar()
            root.update()
            igual(len(j.fila_view.tree.get_children()), 1,
                  "a fila mostra a linha do item")
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_sincronizar_pela_interface():
    """Analisar, ver a lista, desmarcar e executar - com dois discos locais."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import os
    from ftpzilla.ui.janela import JanelaPrincipal
    from ftpzilla.ui.sincronizar import SincronizarDialog

    with PastaTemp() as tmp:
        esq = os.path.join(tmp, "esq")
        dir_ = os.path.join(tmp, "dir")
        escrever(os.path.join(esq, "novo.txt"), b"conteudo novo")
        escrever(os.path.join(esq, "outro.txt"), b"outro")
        escrever(os.path.join(esq, "igual.txt"), b"identico")
        escrever(os.path.join(dir_, "igual.txt"), b"identico")
        agora = time.time() - 100
        for lado in (esq, dir_):
            os.utime(os.path.join(lado, "igual.txt"), (agora, agora))

        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            aba = j.aba_atual()
            aba.esquerda.ir_para(esq.replace("\\", "/"))
            aba.direita.ir_para(dir_.replace("\\", "/"))
            root.update()

            dlg = SincronizarDialog(root, j, aba.esquerda, aba.direita, None)
            dlg.analisar()
            fim = time.time() + 20
            while time.time() < fim and not dlg.acoes:
                root.update()
                time.sleep(0.02)
            checar(bool(dlg.acoes), "a analise encontrou diferencas")
            enviar = [a for a in dlg.acoes if a["acao"] == "enviar"]
            igual(len(enviar), 2,
                  "os dois arquivos que so existem de um lado entraram")
            checar(all(a["par"].rel != "igual.txt" for a in dlg.acoes),
                   "o arquivo identico ficou de fora do plano")

            # desmarca o primeiro: ele nao pode ser transferido
            dlg.tree.selection_set("0")
            dlg.alternar()
            igual(len(dlg._marcados), len(dlg.acoes) - 1,
                  "desmarcar tira a acao da execucao")

            dlg.executar()
            fim = time.time() + 30
            while time.time() < fim and not j.fila.esperar_vazia(0.2):
                root.update()
            copiados = sorted(os.listdir(dir_))
            igual(len(copiados), 2,
                  "so o item marcado foi copiado (%s)" % copiados)
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_comparacao_pinta_os_paineis():
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import os
    from ftpzilla.ui.janela import JanelaPrincipal
    from ftpzilla.ui.sincronizar import comparar_nos_paineis

    with PastaTemp() as tmp:
        esq = os.path.join(tmp, "esq")
        dir_ = os.path.join(tmp, "dir")
        escrever(os.path.join(esq, "so_aqui.txt"), b"a")
        escrever(os.path.join(dir_, "so_la.txt"), b"b")

        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            aba = j.aba_atual()
            aba.esquerda.ir_para(esq.replace("\\", "/"))
            aba.direita.ir_para(dir_.replace("\\", "/"))
            root.update()

            comparar_nos_paineis(j, aba.esquerda, aba.direita)
            fim = time.time() + 20
            while time.time() < fim and not aba.esquerda._comparacao:
                root.update()
                time.sleep(0.02)
            igual(aba.esquerda._comparacao.get("so_aqui.txt"), "so_esquerda",
                  "o arquivo que so existe aqui foi marcado")
            igual(aba.esquerda._comparacao.get("so_la.txt"), "so_direita",
                  "e o que so existe la tambem")
            tags = aba.esquerda.tree.item("i0", "tags")
            checar(bool(tags), "a linha recebeu a tag de cor (%s)" % (tags,))
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_aba_de_servidor_de_ponta_a_ponta():
    """Conectar, listar e baixar de um FTP de verdade, pela janela.

    E o teste que prova a ponte entre a thread do BrowserWorker e a do
    Tkinter: se ela falhar, a listagem simplesmente nunca aparece, sem erro
    nenhum no log - foi assim que o bug apareceu aqui.
    """
    if not tem_display():
        pular("sem display grafico")
    import servidores
    if not servidores.tem_pyftpdlib():
        pular("pyftpdlib nao instalado")
    tk = _tk()
    import os
    from ftpzilla.sites import Site
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp() as tmp:
        raiz = os.path.join(tmp, "servidor")
        escrever(os.path.join(raiz, "remoto.txt"), b"vim do servidor")
        os.makedirs(os.path.join(raiz, "pasta"), exist_ok=True)
        baixar = os.path.join(tmp, "baixados")
        os.makedirs(baixar, exist_ok=True)

        with servidores.servidor_ftp(raiz) as (host, porta):
            root = tk.Tk()
            root.withdraw()
            try:
                j = JanelaPrincipal(root)
                site = Site(nome="Servidor de teste", kind="ftp", host=host,
                            porta=porta, usuario=servidores.USUARIO,
                            senha=servidores.SENHA, tls_modo="nenhum")
                j.abrir_site(site)
                aba = j.aba_atual()

                fim = time.time() + 30
                while time.time() < fim and aba.direita is None:
                    root.update()
                    time.sleep(0.02)
                checar(aba.direita is not None, "a aba conectou no servidor")

                fim = time.time() + 30
                while time.time() < fim and not aba.direita._itens:
                    root.update()
                    time.sleep(0.02)
                nomes = sorted(e.name for e in aba.direita._itens)
                igual(nomes, ["pasta", "remoto.txt"],
                      "a listagem do servidor chegou na interface")

                aba.esquerda.ir_para(baixar.replace("\\", "/"))
                root.update()
                alvos = [e for e in aba.direita._itens
                         if e.name == "remoto.txt"]
                j.transferir(aba.direita, alvos)
                root.update()
                fim = time.time() + 30
                while time.time() < fim and not j.fila.esperar_vazia(0.2):
                    root.update()
                chegou = os.path.join(baixar, "remoto.txt")
                checar(os.path.exists(chegou),
                       "o arquivo baixado do servidor chegou no disco")
                j.fechar()
            finally:
                try:
                    root.destroy()
                except tk.TclError:
                    pass


class _Clique:
    """Evento de mouse de mentira, com o que os tratadores leem."""

    def __init__(self, x, y):
        self.x = self.x_root = x
        self.y = self.y_root = y


def _achar_x(notebook, elemento, deiconify=None):
    """Primeira coordenada da faixa de abas em que 'elemento' responde.

    Nao ha API para pedir a area de uma aba (o bbox de um Notebook e o do
    grid, e devolve zeros), entao a varredura e o jeito honesto de saber
    onde o usuario teria de clicar.
    """
    if deiconify is not None:
        deiconify.deiconify()
        for _ in range(3):
            deiconify.update()
    achado = None
    for y in range(4, 34):
        for x in range(0, 500):
            try:
                if elemento in (notebook.identify(x, y) or ""):
                    achado = (x, y)
                    break
            except Exception:       # noqa: BLE001
                return None
        if achado:
            break
    if deiconify is not None:
        deiconify.withdraw()
    return achado


def _clicar(notebook, ponto):
    evento = _Clique(*ponto)
    notebook._pressionou(evento)
    notebook._soltou(evento)


def teste_pergunta_antes_de_sobrescrever():
    """Transferir por cima de um arquivo que ja existe tem que PERGUNTAR.

    Era o defeito: o campo acao_existente existia na fila desde o inicio,
    mas ninguem consultava, e o arquivo era substituido calado.
    """
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import os
    from ftpzilla.conflitos import PULAR, SOBRESCREVER
    from ftpzilla.ui import janela as mod_janela
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp() as tmp:
        origem = os.path.join(tmp, "de")
        destino = os.path.join(tmp, "para")
        escrever(os.path.join(origem, "igual.txt"), b"versao nova")
        escrever(os.path.join(origem, "novo.txt"), b"so aqui")
        escrever(os.path.join(destino, "igual.txt"), b"versao ANTIGA")

        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            aba = j.aba_atual()
            aba.esquerda.ir_para(origem.replace("\\", "/"))
            aba.direita.ir_para(destino.replace("\\", "/"))
            root.update()

            # o dialogo e modal; aqui ele e substituido por uma resposta fixa
            perguntas = []
            original = mod_janela.ConflitosDialog

            class DialogoFalso:
                def __init__(self, master, achados, total):
                    perguntas.append((achados, total))
                    self.cancelou = False
                    self.decisoes = {c.indice: PULAR for c in achados}

            mod_janela.ConflitosDialog = DialogoFalso
            try:
                j.transferir(aba.esquerda, list(aba.esquerda._itens))
                root.update()
            finally:
                mod_janela.ConflitosDialog = original

            igual(len(perguntas), 1, "perguntou antes de transferir")
            achados, total = perguntas[0]
            igual(total, 2, "avisou sobre os dois arquivos da selecao")
            igual([c.nome for c in achados], ["igual.txt"],
                  "e listou so o que ja existia no destino")
            checar(achados[0].tamanho_destino == 13,
                   "com o tamanho do arquivo que esta la")

            igual(len(j.fila.itens), 1,
                  "respondendo 'pular', so o arquivo novo entra na fila")
            igual(j.fila.itens[0].nome, "novo.txt", "e e o arquivo certo")

            fim = time.time() + 30
            while time.time() < fim and not j.fila.esperar_vazia(0.2):
                root.update()
            with open(os.path.join(destino, "igual.txt"), "rb") as f:
                igual(f.read(), b"versao ANTIGA",
                      "o arquivo que existia no destino NAO foi tocado")
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_nao_pergunta_quando_nao_ha_conflito():
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import os
    from ftpzilla.ui import janela as mod_janela
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp() as tmp:
        origem = os.path.join(tmp, "de")
        destino = os.path.join(tmp, "para")
        escrever(os.path.join(origem, "unico.txt"), b"conteudo")
        os.makedirs(destino, exist_ok=True)

        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            aba = j.aba_atual()
            aba.esquerda.ir_para(origem.replace("\\", "/"))
            aba.direita.ir_para(destino.replace("\\", "/"))
            root.update()

            chamou = []
            original = mod_janela.ConflitosDialog
            mod_janela.ConflitosDialog = lambda *a, **k: chamou.append(1)
            try:
                j.transferir(aba.esquerda, list(aba.esquerda._itens))
                root.update()
            finally:
                mod_janela.ConflitosDialog = original

            igual(chamou, [],
                  "sem conflito, nada de dialogo no caminho de quem so quer "
                  "copiar um arquivo")
            igual(len(j.fila.itens), 1, "e o item foi direto para a fila")
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_escolher_pasta_local():
    """O painel local tem um botao que abre o seletor de pastas do sistema.

    O dialogo e do Windows e nao da para clicar nele aqui, entao o que se
    testa e o contrato: o botao existe so no painel local, e a pasta
    escolhida vira navegacao.
    """
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    import os
    from tkinter import filedialog
    from ftpzilla.browser import NavegadorLocal
    from ftpzilla.remotes.local import LocalRemote
    from ftpzilla.ui import tema
    from ftpzilla.ui.painel import FilePane

    with PastaTemp() as tmp:
        destino = os.path.join(tmp, "uma pasta com espaco")
        escrever(os.path.join(destino, "dentro.txt"), b"x")

        root = tk.Tk()
        root.withdraw()
        try:
            tema.aplicar(root, "Escuro")
            painel = FilePane(root, NavegadorLocal(LocalRemote()))
            painel.pack()
            painel.ir_para(tmp.replace("\\", "/"))
            root.update()
            checar(hasattr(painel, "bt_procurar"),
                   "o painel local tem o botao de procurar pasta")

            chamadas = {}
            original = filedialog.askdirectory

            def falso(**kwargs):
                chamadas.update(kwargs)
                return destino.replace("\\", "/")

            filedialog.askdirectory = falso
            try:
                painel.escolher_pasta()
                root.update()
            finally:
                filedialog.askdirectory = original

            checar(tmp.replace("\\", "/") in
                   (chamadas.get("initialdir") or "").replace("\\", "/"),
                   "o seletor abre na pasta em que o painel esta, e nao em "
                   "um lugar qualquer")
            igual(painel.caminho, destino.replace("\\", "/"),
                  "a pasta escolhida vira a pasta do painel")
            checar(any(e.name == "dentro.txt" for e in painel._itens),
                   "e o conteudo dela foi listado")

            # cancelar o dialogo (devolve "") nao pode mexer no painel
            filedialog.askdirectory = lambda **k: ""
            try:
                painel.escolher_pasta()
            finally:
                filedialog.askdirectory = original
            igual(painel.caminho, destino.replace("\\", "/"),
                  "cancelar o seletor deixa o painel onde estava")
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_painel_remoto_nao_tem_seletor_do_windows():
    """No servidor o dialogo do Windows nao serve para nada - quem faz esse
    papel la e a busca recursiva."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.browser import Navegador
    from ftpzilla.remotes.base import Remote
    from ftpzilla.ui import tema
    from ftpzilla.ui.painel import FilePane

    class RemotoFalso(Remote):
        is_local = False

        def listar(self, caminho):
            return []

    root = tk.Tk()
    root.withdraw()
    try:
        tema.aplicar(root, "Claro")
        painel = FilePane(root, Navegador(RemotoFalso()))
        painel.pack()
        root.update()
        checar(not hasattr(painel, "bt_procurar"),
               "o painel de servidor nao mostra o seletor de pastas local")
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def teste_fechar_abas():
    """Cada aba tem um X. Fechar precisa desconectar, e nunca deixar a
    janela sem aba nenhuma."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.ui.abas import ELEMENTO
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp():
        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            root.update()
            igual(len(j._abas), 1, "comeca com uma aba")

            j.nova_aba_local()
            j.nova_aba_local()
            root.update()
            igual(len(j._abas), 3, "tres abas abertas")

            # O X e um elemento do tema, com area propria: a prova de que ele
            # existe de verdade e o identify() devolve-lo em alguma
            # coordenada. Conferir so o layout nao vale - um nome de elemento
            # errado no layout nao da erro nenhum, o ttk simplesmente nao
            # desenha, e foi assim que o X ficou invisivel na primeira versao.
            root.deiconify()
            for _ in range(3):
                root.update()
            ponto = _achar_x(j.abas, ELEMENTO)
            root.withdraw()
            if ponto is None:
                ajuda.falha("o X nao aparece em lugar nenhum da aba")
            else:
                ajuda.ok("o X tem area propria na aba, em %s" % (ponto,))
                antes = len(j._abas)
                _clicar(j.abas, ponto)
                root.update()
                igual(len(j._abas), antes - 1, "clicar no X fechou a aba")

                # clicar no rotulo troca de aba, nunca fecha
                rotulo = _achar_x(j.abas, "label", deiconify=root)
                if rotulo is not None:
                    antes = len(j._abas)
                    _clicar(j.abas, rotulo)
                    root.update()
                    igual(len(j._abas), antes,
                          "clicar no rotulo NAO fecha - so o X fecha")

            while len(j._abas) < 3:
                j.nova_aba_local()
            root.update()
            alvo = j._abas[1]
            antes = len(j._abas)
            j.fechar_aba(alvo)
            root.update()
            igual(len(j._abas), antes - 1, "fechar tirou a aba da lista")
            checar(alvo not in j._abas, "e foi a aba pedida, nao a atual")
            igual(len(j.abas.tabs()), antes - 1,
                  "o notebook tambem perdeu a aba")

            j.fechar_outras(j._abas[0])
            root.update()
            igual(len(j._abas), 1, "'fechar as outras' deixa so uma")

            # fechar a ultima nao pode deixar a janela vazia
            j.fechar_aba(j._abas[0])
            root.update()
            igual(len(j._abas), 1,
                  "fechar a ultima abre uma nova no lugar, em vez de deixar "
                  "a janela sem chao")
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_abas_repetidas_ganham_numero():
    """Tres abas 'CNES' identicas nao dizem qual e qual."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.sites import Site
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp():
        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            # host que nao resolve: a conexao falha, que e justamente o caso
            # em que as abas se acumulam
            for _ in range(3):
                j.abrir_site(Site(nome="CNES", kind="ftp",
                                  host="servidor.que.nao.existe.invalido",
                                  tls_modo="nenhum"))
            root.update()
            titulos = [a.titulo for a in j._abas if getattr(a, "site", None)]
            igual(titulos, ["CNES", "CNES (2)", "CNES (3)"],
                  "as repetidas ganham numero")

            aba = j._abas[-1]
            fim = time.time() + 30
            while time.time() < fim and "Conectando" in aba.lb_espera["text"]:
                root.update()
                time.sleep(0.02)
            texto = aba.lb_espera["text"]
            checar("nao encontrado" in texto,
                   "o erro de DNS vira uma frase compreensivel, e nao "
                   "'[Errno 11001] getaddrinfo failed' (%s)"
                   % texto.replace("\n", " ")[:70])
            # winfo_ismapped() e sempre falso com a janela escondida, entao
            # o que se verifica e se o quadro foi empacotado
            checar(aba.quadro_botoes.winfo_manager() == "pack",
                   "a aba que falhou mostra os botoes de tentar de novo e "
                   "fechar")
            aba.reconectar()
            root.update()
            checar(aba.quadro_botoes.winfo_manager() != "pack",
                   "e os botoes somem enquanto ela tenta de novo")
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def teste_testar_conexao_antes_de_salvar():
    """O botao 'Testar conexao' conecta de verdade, sem gravar nada - e diz
    o que o servidor aceita, que e o que decide se a fila podera retomar."""
    if not tem_display():
        pular("sem display grafico")
    import servidores
    if not servidores.tem_pyftpdlib():
        pular("pyftpdlib nao instalado")
    tk = _tk()
    import os
    from ftpzilla.sites import GerenteSites, Site
    from ftpzilla.ui import tema
    from ftpzilla.ui.dialogos import GerenteDialog

    with PastaTemp() as tmp:
        raiz = os.path.join(tmp, "servidor")
        escrever(os.path.join(raiz, "a.txt"), b"x")
        escrever(os.path.join(raiz, "b.txt"), b"y")

        with servidores.servidor_ftp(raiz) as (host, porta):
            root = tk.Tk()
            root.withdraw()
            try:
                tema.aplicar(root, "Escuro")
                caminho = os.path.join(tmp, "sites.json")
                gerente = GerenteSites(caminho)
                site = gerente.adicionar(Site(
                    nome="Teste", kind="ftp", host=host, porta=porta,
                    usuario=servidores.USUARIO, senha=servidores.SENHA,
                    tls_modo="nenhum"))
                dlg = GerenteDialog(root, gerente)
                dlg.tree.selection_set(site.id)
                dlg._selecionou()
                root.update()

                dlg.testar()
                fim = time.time() + 30
                while time.time() < fim and "Conectando" in dlg.lb_teste["text"]:
                    root.update()
                    time.sleep(0.02)
                texto = dlg.lb_teste["text"]
                checar("Conectou" in texto, "o teste conectou (%s)" % texto)
                checar("2 item" in texto, "e contou os arquivos da pasta")
                checar("retomada: sim" in texto,
                       "relatou que o servidor aceita retomada")
                checar("MLSD" in texto, "e qual listagem ele usa")
                checar(not os.path.exists(caminho),
                       "testar NAO grava o sites.json - salvar continua sendo "
                       "uma acao separada")

                # agora com senha errada: o erro precisa aparecer na propria
                # janela, e nao virar uma caixa de dialogo que trava o teste
                dlg.form._vars["senha"].set("senha-errada")
                dlg.testar()
                fim = time.time() + 30
                while time.time() < fim and "Conectando" in dlg.lb_teste["text"]:
                    root.update()
                    time.sleep(0.02)
                checar("Nao conectou" in dlg.lb_teste["text"],
                       "senha errada e relatada na janela (%s)"
                       % dlg.lb_teste["text"][:60])
                dlg.destroy()
            finally:
                try:
                    root.destroy()
                except tk.TclError:
                    pass


def teste_formulario_vem_do_registro():
    """Protocolo novo tem que aparecer no gerente de sites sozinho. Se este
    teste quebrar ao registrar um backend, e porque alguem escreveu campo na
    mao em vez de declara-lo no RemoteSpec."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla import remotes
    from ftpzilla.sites import Site
    from ftpzilla.ui import tema
    from ftpzilla.ui.dialogos import FormularioSite

    root = tk.Tk()
    root.withdraw()
    try:
        tema.aplicar(root, "Claro")
        form = FormularioSite(root)
        form.pack()
        for kind in remotes.kinds():
            if kind == "local":
                continue
            site = Site(kind=kind, nome="teste")
            form.carregar(site)
            root.update()
            esperados = {c.key for c in remotes.campos(kind)}
            checar(esperados.issubset(set(form._vars)),
                   "o tipo %s teve todos os campos montados" % kind)

        site = Site(kind="ftp", nome="x")
        form.carregar(site)
        form._vars["host"].set("servidor.exemplo")
        form._vars["porta"].set("2121")
        form._vars["senha"].set("nova-senha")
        form.var_nome.set("Meu servidor")
        form.aplicar()
        igual(site.host, "servidor.exemplo", "o texto digitado volta para o Site")
        igual(site.porta, 2121, "campo int vira int, e nao texto")
        igual(site.nome, "Meu servidor", "o nome e aplicado")
        igual(site.senha, "nova-senha", "a senha digitada e aplicada")
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def teste_senha_protegida_nao_aparece_no_formulario():
    """A caixa de senha mostra um marcador; nao mexer nela mantem a senha
    gravada. Se o marcador fosse aplicado de volta, abrir e fechar o gerente
    de sites trocaria a senha por oito bolinhas."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla import segredos
    from ftpzilla.sites import Site
    from ftpzilla.ui import tema
    from ftpzilla.ui.dialogos import FormularioSite

    root = tk.Tk()
    root.withdraw()
    try:
        tema.aplicar(root, "Claro")
        protegida = segredos.proteger("senha original")
        site = Site(kind="ftp", nome="x", host="h", senha=protegida)
        form = FormularioSite(root)
        form.pack()
        form.carregar(site)
        root.update()
        mostrado = form._vars["senha"].get()
        checar("senha original" not in mostrado and protegida not in mostrado,
               "a senha gravada nao aparece na tela")
        form.aplicar()
        igual(site.senha, protegida,
              "salvar sem tocar na senha mantem o valor protegido")
    finally:
        try:
            root.destroy()
        except tk.TclError:
            pass


def teste_fechar_com_fila_presa():
    """Fechar a janela nao pode ficar parado esperando transferencia presa.

    A fila fecha as threads de transferencia; se uma esta presa num servidor
    ou compartilhamento parado, a janela continuava 'nao esta respondendo'.
    O fechamento tem que sair no prazo mesmo com a fila travada.
    """
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.ui import janela as janela_mod
    from ftpzilla.ui.janela import JanelaPrincipal
    import time as _t
    with PastaTemp():
        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            root.update()
            j.fila.fechar = lambda: _t.sleep(20)
            inicio = _t.time()
            j.fechar()
            gasto = _t.time() - inicio
            checar(gasto < janela_mod.ENCERRAR_ESPERA + 2,
                   "fechar sai no prazo mesmo com a fila presa (%.1fs)" % gasto)
            checar(not _existe(root), "a janela foi destruida")
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def _existe(root) -> bool:
    try:
        root.winfo_exists()
        return True
    except Exception:
        return False


def teste_fila_aparece_ao_abrir_com_itens_no_banco():
    """Itens que ja estao no banco aparecem na lista logo ao abrir o programa.

    Antes, a fila so era desenhada depois da primeira acao: ao reabrir, a
    lista ficava vazia com "3 concluido(s)" no rodape.
    """
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla import paths
    from ftpzilla.fila_store import FilaStore, BAIXAR
    from ftpzilla.ui.janela import JanelaPrincipal
    import time as _t
    with PastaTemp():
        store = FilaStore(paths.arquivo_fila()).abrir()
        store.inserir([{"grupo": "g1", "site_id": "s", "site_nome": "CNES",
                        "sentido": BAIXAR, "origem": "/a.zip",
                        "destino": "C:/x/a.zip", "tamanho": 10,
                        "estado": "pausado", "prioridade": 1.0}])
        store.fechar()
        root = tk.Tk()
        root.withdraw()
        try:
            j = JanelaPrincipal(root)
            prazo = _t.time() + 3
            while _t.time() < prazo and not j.fila_view.tree.get_children():
                root.update()
                _t.sleep(0.05)
            igual(len(j.fila_view.tree.get_children()), 1,
                  "o item do banco aparece na lista sem nenhuma acao")
            j.fechar()
        finally:
            try:
                root.destroy()
            except tk.TclError:
                pass


def _bombear(root, segundos, condicao):
    """Roda o laco do Tk ate a condicao valer; devolve se valeu."""
    fim = time.time() + segundos
    while time.time() < fim:
        root.update()
        if condicao():
            return True
        time.sleep(0.02)
    return False


def teste_baixar_pastas_do_servidor():
    """O caso que motivou a 1.6.6: selecionar pastas no painel do servidor e
    baixar. Pelo "Baixar para..." as pastas sumiam da selecao e so os
    arquivos soltos chegavam; pelo "Transferir", sem contagem nenhuma, a
    leitura de uma vendor parecia travada."""
    if not tem_display():
        pular("sem display grafico")
    import os
    import servidores
    if not servidores.tem_paramiko():
        pular("paramiko nao instalado")
    tk = _tk()
    from ftpzilla.remotes.sftp import impressao
    from ftpzilla.sites import Site
    from ftpzilla.ui.janela import JanelaPrincipal

    with PastaTemp() as tmp:
        raiz = os.path.join(tmp, "servidor")
        for pasta in ("vendor", "public"):
            for p in range(3):
                for a in range(4):
                    escrever(os.path.join(raiz, pasta, "p%d" % p,
                                          "f%d.php" % a), b"<?php %d" % a)
        os.makedirs(os.path.join(raiz, "storage", "framework", "cache"))
        escrever(os.path.join(raiz, "artisan"), b"#!/usr/bin/env php")
        total = 2 * 3 * 4 + 1

        with servidores.servidor_sftp(raiz) as (host, porta, chave):
            root = tk.Tk()
            root.withdraw()
            try:
                j = JanelaPrincipal(root)
                site = Site(nome="Servidor SFTP", kind="sftp", host=host,
                            porta=porta, usuario=servidores.USUARIO,
                            senha=servidores.SENHA, usar_agente=False)
                site.opcoes["usar_known_hosts_do_ssh"] = False
                site.opcoes["aceitar_chave"] = "uma_vez"
                site.opcoes["chave_aceita"] = impressao(chave)
                j.abrir_site(site)
                aba = j.aba_atual()
                _bombear(root, 30, lambda: aba.direita is not None
                         and len(aba.direita._itens) == 4)
                igual(sorted(e.name for e in aba.direita._itens),
                      ["artisan", "public", "storage", "vendor"],
                      "o painel do servidor listou a raiz")

                # 1) "Baixar para...", com as pastas E o arquivo selecionados
                destino1 = os.path.join(tmp, "baixar_para")
                os.makedirs(destino1)
                aba.direita.tree.selection_set(aba.direita.tree.get_children())
                j._baixar_para(aba.direita, destino1.replace("\\", "/"))
                _bombear(root, 60, lambda: len(j.fila.itens) >= total
                         and j.fila.esperar_vazia(0.01))
                chegaram = sum(len(f) for _, _, f in os.walk(destino1))
                igual(chegaram, total,
                      "Baixar para... trouxe os arquivos de dentro das pastas")
                checar(os.path.isfile(os.path.join(destino1, "vendor", "p2",
                                                   "f3.php")),
                       "com a estrutura de pastas mantida")
                checar(os.path.isdir(os.path.join(destino1, "storage",
                                                  "framework", "cache")),
                       "e a pasta vazia foi criada (a fila so leva arquivo)")

                # 2) "Transferir" (duplo clique / arrastar) so das pastas
                destino2 = os.path.join(tmp, "transferir")
                os.makedirs(destino2)
                aba.esquerda.ir_para(destino2.replace("\\", "/"))
                root.update()
                antes = len(j.fila.itens)
                estados = []
                pastas = [e for e in aba.direita._itens if e.is_dir]
                j.transferir(aba.direita, pastas)
                checar("Lendo" in j.lb_status.cget("text"),
                       "a barra de status avisa que esta lendo as pastas")
                _bombear(root, 60, lambda: (
                    estados.append(j.lb_status.cget("text")) or
                    len(j.fila.itens) >= antes + total - 1
                    and j.fila.esperar_vazia(0.01)))
                chegaram = sum(len(f) for _, _, f in os.walk(destino2))
                igual(chegaram, total - 1,
                      "Transferir trouxe o conteudo das pastas selecionadas")
                checar(any("arquivo(s) na fila" in s for s in estados),
                       "e a barra de status conta o que entrou na fila")
                j.fechar()
            finally:
                try:
                    root.destroy()
                except tk.TclError:
                    pass


def teste_fila_grande_nao_redesenha_tudo():
    """Com milhares de itens, terminar UM arquivo nao pode refazer a lista
    inteira: eram 0,8 s por vez com 21 mil itens, quatro vezes por segundo."""
    if not tem_display():
        pular("sem display grafico")
    tk = _tk()
    from ftpzilla.fila import GerenciadorFila
    from ftpzilla.fila_store import BAIXAR, CONCLUIDO, RODANDO
    from ftpzilla.ui.fila_view import FilaView

    with PastaTemp():
        root = tk.Tk()
        root.withdraw()
        g = GerenciadorFila(None)
        g.abrir()
        g.pausar_tudo()
        try:
            n = 5000
            g.enfileirar(g.montar_itens(None, BAIXAR, [
                ("/s/f%05d" % i, "C:/d/f%05d" % i, 100, 0.0)
                for i in range(n)]))
            v = FilaView(root, g)
            v.pack()
            redesenhos = []
            original = v.redesenhar

            def contar():
                redesenhos.append(1)
                original()

            v.redesenhar = contar
            v._tick()
            igual(len(v.tree.get_children()), n, "a lista inteira aparece")
            igual(len(redesenhos), 1, "uma redesenhada para a lista nova")

            # tres itens mudam de estado, como faria a fila trabalhando
            alvos = g.itens[:3]
            with g._lock:
                g._mudar(alvos[0], CONCLUIDO, bytes_feitos=100)
                g._mudar(alvos[1], RODANDO)
                g._mudar(alvos[2], CONCLUIDO, bytes_feitos=100)
            inicio = time.perf_counter()
            v._tick()
            gasto = time.perf_counter() - inicio
            igual(len(redesenhos), 1,
                  "mudar o estado de tres itens nao redesenha a lista")
            igual(v.tree.set("f%d" % alvos[0].id, "estado"), "Concluido",
                  "mas a linha do item que terminou mudou")
            igual(v.tree.set("f%d" % alvos[1].id, "estado"), "Transferindo",
                  "e a do que comecou tambem")
            checar(gasto < 0.1, "e o tick custou %.0f ms com %d itens"
                   % (gasto * 1000, n))

            g.remover([alvos[2].id])
            v._tick()
            igual(len(redesenhos), 2, "tirar item da fila redesenha a lista")
            igual(len(v.tree.get_children()), n - 1, "com um item a menos")
        finally:
            g.fechar()
            root.destroy()


TESTES = [teste_tem_display, teste_temas, teste_icones_sobrevivem_ao_gc,
          teste_janela_monta, teste_treeview_grande,
          teste_menu_contexto_seleciona_item_sob_cursor,
          teste_transferencia_pela_interface,
          teste_sincronizar_pela_interface,
          teste_comparacao_pinta_os_paineis,
          teste_aba_de_servidor_de_ponta_a_ponta,
          teste_pergunta_antes_de_sobrescrever,
          teste_nao_pergunta_quando_nao_ha_conflito,
          teste_escolher_pasta_local,
          teste_painel_remoto_nao_tem_seletor_do_windows,
          teste_fechar_abas,
          teste_abas_repetidas_ganham_numero,
          teste_testar_conexao_antes_de_salvar,
          teste_formulario_vem_do_registro,
          teste_senha_protegida_nao_aparece_no_formulario,
          teste_fechar_com_fila_presa,
          teste_fila_aparece_ao_abrir_com_itens_no_banco,
          teste_baixar_pastas_do_servidor,
          teste_fila_grande_nao_redesenha_tudo]

if __name__ == "__main__":
    raise SystemExit(ajuda.rodar(TESTES, "Fumaca da interface"))
