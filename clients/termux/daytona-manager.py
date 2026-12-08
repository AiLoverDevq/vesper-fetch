#!/data/data/com.termux/files/usr/bin/python
import argparse, getpass, hashlib, json, os, pathlib, shutil, subprocess, sys, urllib.error, urllib.parse, urllib.request

BASE = "https://app.daytona.io/api"
HOME = pathlib.Path.home()
CONFIG_DIR = HOME / ".config" / "daytona"
KEY_FILE = CONFIG_DIR / "api_key"
MAX_TRANSFER_BYTES = 1800 * 1024 * 1024

def read_key():
    try: key = KEY_FILE.read_text().strip()
    except FileNotFoundError: key = ""
    if not key:
        print("API key não configurada. Execute: daytona auth login", file=sys.stderr)
        raise SystemExit(2)
    return key

def request(method, path, payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    headers = {"Authorization": "Bearer " + read_key(), "Accept": "application/json"}
    if data is not None: headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            raw = response.read()
            if not raw: return {}
            try: return json.loads(raw)
            except json.JSONDecodeError: return {"message": raw.decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")
        if e.code == 401: print("API key recusada (401). Rode: daytona auth login", file=sys.stderr)
        else: print(f"Daytona API HTTP {e.code}: {detail[:700]}", file=sys.stderr)
        raise SystemExit(1)
    except Exception as e:
        print(f"Falha de conexão: {type(e).__name__}: {e}", file=sys.stderr)
        raise SystemExit(1)

def show_sandboxes(data):
    items = data if isinstance(data, list) else data.get("items", [])
    if not items:
        print("Nenhum ambiente encontrado."); return
    print(f"{'NAME':24} {'STATE':14} {'CPU':>4} {'RAM':>6} {'DISK':>6}  ID")
    for s in items:
        print(f"{str(s.get('name','-'))[:24]:24} {str(s.get('state','-'))[:14]:14} {str(s.get('cpu','-')):>4} {str(s.get('memory','-')):>6} {str(s.get('disk','-')):>6}  {s.get('id','-')}")

def main():
    p = argparse.ArgumentParser(prog="daytona", description="Gerenciador Daytona para Termux")
    sub = p.add_subparsers(dest="command", required=True)
    auth = sub.add_parser("auth", help="gerenciar a API key"); auth.add_argument("action", choices=["login", "status", "logout"])
    sub.add_parser("list", aliases=["ls"], help="listar ambientes")
    info = sub.add_parser("info", help="detalhes de um ambiente"); info.add_argument("sandbox")
    start = sub.add_parser("start", help="iniciar/retomar um ambiente"); start.add_argument("sandbox")
    stop = sub.add_parser("stop", help="parar um ambiente"); stop.add_argument("sandbox")
    create = sub.add_parser("create", help="criar ambiente (pode gerar cobrança)")
    create.add_argument("--name", required=True); create.add_argument("--snapshot", required=True); create.add_argument("--auto-stop", type=int, default=15)
    ssh = sub.add_parser("ssh", help="gerar token temporário e conectar via SSH")
    ssh.add_argument("sandbox"); ssh.add_argument("--expires", type=int, default=60)
    ssh.add_argument("--reverse-forward", action="append", default=[], metavar="REMOTE:LOCAL")
    ssh.add_argument("--upload", metavar="LOCAL:REMOTE")
    ssh.add_argument("--download", metavar="REMOTE:LOCAL")
    ssh.add_argument("--sha256", default="", help="SHA-256 esperado para --download")
    ssh.add_argument("--max-bytes", type=int, default=MAX_TRANSFER_BYTES, help="limite de bytes para --download")
    ssh.add_argument("remote_command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    if a.command == "auth":
        if a.action == "login":
            key = getpass.getpass("Cole sua Daytona API key (entrada oculta): ").strip()
            if not key: print("Nenhuma chave informada."); return
            req = urllib.request.Request(BASE + "/sandbox", headers={"Authorization": "Bearer " + key, "Accept": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=30) as r: data = json.loads(r.read() or b"{}")
            except urllib.error.HTTPError as e: print(f"Chave não validada: HTTP {e.code}. A chave salva não foi alterada."); return
            except Exception as e: print(f"Não foi possível validar: {e}. A chave salva não foi alterada."); return
            CONFIG_DIR.mkdir(parents=True, exist_ok=True); os.chmod(CONFIG_DIR, 0o700)
            tmp = KEY_FILE.with_suffix(".tmp"); tmp.write_text(key + "\n"); os.chmod(tmp, 0o600)
            tmp.replace(KEY_FILE); os.chmod(KEY_FILE, 0o600)
            count = len(data.get("items", [])) if isinstance(data, dict) else 0
            print(f"API key validada e salva com permissão 600. Ambientes encontrados: {count}.")
        elif a.action == "status":
            if KEY_FILE.is_file() and KEY_FILE.stat().st_size:
                print("Arquivo de API key existe (conteúdo oculto)."); print("Permissões:", oct(KEY_FILE.stat().st_mode & 0o777))
            else: print("API key não configurada.")
        else:
            if KEY_FILE.exists(): KEY_FILE.unlink(); print("API key local removida.")
            else: print("Nenhuma API key salva.")
        return
    if a.command in ("list", "ls"): show_sandboxes(request("GET", "/sandbox")); return
    if a.command == "info":
        print(json.dumps(request("GET", "/sandbox/" + urllib.parse.quote(a.sandbox, safe="")), indent=2, ensure_ascii=False)); return
    if a.command == "start":
        print(json.dumps(request("POST", "/sandbox/" + urllib.parse.quote(a.sandbox, safe="") + "/start"), indent=2, ensure_ascii=False)); return
    if a.command == "stop":
        if input(f"Parar '{a.sandbox}'? Isso interrompe processos ativos. Digite STOP para confirmar: ") != "STOP": print("Cancelado."); return
        print(json.dumps(request("POST", "/sandbox/" + urllib.parse.quote(a.sandbox, safe="") + "/stop"), indent=2, ensure_ascii=False)); return
    if a.command == "create":
        print("A criação de um ambiente pode gerar custos na conta Daytona.")
        if input(f"Criar '{a.name}' usando o snapshot '{a.snapshot}'? Digite CREATE para confirmar: ") != "CREATE": print("Cancelado."); return
        print(json.dumps(request("POST", "/sandbox", {"name": a.name, "snapshot": a.snapshot, "autoStopInterval": a.auto_stop}), indent=2, ensure_ascii=False)); return
    if a.command == "ssh":
        if not 1 <= a.expires <= 1440: print("A validade deve ficar entre 1 e 1440 minutos.", file=sys.stderr); return
        if a.download and a.upload: print("Use --upload ou --download, não ambos.", file=sys.stderr); return
        if not shutil.which("ssh"): print("Cliente SSH não encontrado. Instale com: pkg install openssh", file=sys.stderr); return
        sandbox_id = urllib.parse.quote(a.sandbox, safe="")
        access = request("POST", f"/sandbox/{sandbox_id}/ssh-access?expiresInMinutes={a.expires}")
        token = access.get("token") if isinstance(access, dict) else None
        if not token: print("A API não retornou o token SSH esperado.", file=sys.stderr); return
        command = ["ssh", "-o", "StrictHostKeyChecking=accept-new", "-o", "ServerAliveInterval=30"]
        for forward in a.reverse_forward:
            import re
            if not re.fullmatch(r"[0-9]{1,5}:[0-9]{1,5}", forward): print("Porta reversa inválida; use REMOTE:LOCAL.", file=sys.stderr); return
            remote_port, local_port = map(int, forward.split(":"))
            if not (1 <= remote_port <= 65535 and 1 <= local_port <= 65535): print("Porta fora do intervalo permitido.", file=sys.stderr); return
            command.extend(["-R", f"127.0.0.1:{remote_port}:127.0.0.1:{local_port}"])
        command.append(f"{token}@ssh.app.daytona.io")
        remote = list(a.remote_command)
        if remote and remote[0] == "--": remote = remote[1:]
        payload = None; download_target = None; download_tmp = None
        if a.upload:
            import shlex
            if ":" not in a.upload: print("Use --upload arquivo-local:/caminho/remoto", file=sys.stderr); return
            local, destination = a.upload.split(":", 1); local_path = pathlib.Path(local).expanduser()
            if not local_path.is_file() or not destination.startswith("/tmp/vesper-"): print("Arquivo local inválido ou destino fora de /tmp/vesper-*.", file=sys.stderr); return
            payload = local_path.read_bytes(); remote = ["sh", "-lc", "cat > " + shlex.quote(destination)]
        if a.download:
            import re
            if ":" not in a.download: print("Use --download /caminho/remoto:arquivo-local", file=sys.stderr); return
            remote_path, local = a.download.split(":", 1)
            allowed_prefixes = ("/home/daytona/Vesper/", "/home/daytona/.cache/vesper-fetch/", "/tmp/vesper-")
            remote_parts = pathlib.PurePosixPath(remote_path)
            if not remote_parts.is_absolute() or ".." in remote_parts.parts or not any(remote_path.startswith(x) for x in allowed_prefixes):
                print("Download remoto fora dos diretórios permitidos.", file=sys.stderr); return
            if not 1 <= a.max_bytes <= MAX_TRANSFER_BYTES: print("--max-bytes deve ficar entre 1 byte e 1.8 GB.", file=sys.stderr); return
            if a.sha256 and not re.fullmatch(r"[0-9a-fA-F]{64}", a.sha256): print("SHA-256 inválido.", file=sys.stderr); return
            download_target = pathlib.Path(local).expanduser()
            download_target.parent.mkdir(parents=True, exist_ok=True)
            download_tmp = download_target.with_name(download_target.name + ".partial")
            remote = ["cat", remote_path]
        command.extend(remote)
        print(f"Conectando ao ambiente {a.sandbox}; token válido por {a.expires} minutos...")
        try:
            if download_target is not None and download_tmp is not None:
                digest = hashlib.sha256(); total = 0
                process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                try:
                    with download_tmp.open("wb") as output:
                        while True:
                            block = process.stdout.read(1024 * 1024)
                            if not block: break
                            total += len(block)
                            if total > a.max_bytes:
                                process.kill(); raise ValueError("Arquivo excede --max-bytes; transferência cancelada.")
                            output.write(block); digest.update(block)
                    stderr = process.communicate()[1]
                    if process.returncode:
                        raise RuntimeError(stderr.decode("utf-8", "replace")[-1000:] or "Falha no SSH")
                    actual = digest.hexdigest()
                    if a.sha256 and actual.lower() != a.sha256.lower():
                        raise ValueError("SHA-256 não confere; arquivo descartado.")
                    download_tmp.replace(download_target)
                    print(f"Arquivo baixado: {download_target} ({total} bytes) SHA-256 {actual}")
                except Exception:
                    if process.poll() is None: process.kill()
                    process.communicate()
                    download_tmp.unlink(missing_ok=True)
                    raise
                return
            result = subprocess.run(command, input=payload, check=False)
            raise SystemExit(result.returncode)
        except KeyboardInterrupt:
            print("\nConexão encerrada."); return
    if a.command == "ssh-help":
        print("Uso: daytona ssh Compiler"); print("Comando remoto: daytona ssh Compiler -- uname -a")
        print("Token temporário criado automaticamente; validade padrão de 60 minutos."); return

if __name__ == "__main__":
    main()
