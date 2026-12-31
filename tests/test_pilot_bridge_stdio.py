import hashlib,json,os,re,selectors,sqlite3,subprocess,sys

import pytest
from pathlib import Path
from contextlib import closing
from scripts.experimentos.puente_rutas_exploratorio import PilotBridge
CHILD = "import hashlib,shutil,sys\nfrom pathlib import Path\nfrom scripts.experimentos import piloto_rutas_stdio as l\nsource,digest=sys.argv[1:]\ndef copy(dst):\n shutil.copyfile(source,dst)\n if hashlib.sha256(dst.read_bytes()).hexdigest()!=digest: raise ValueError('fixture mismatch')\nl.verified_copy=copy\nraise SystemExit(l.main(['--arm','json-only']))\n"


@pytest.mark.parametrize('arm', ['notice', 'variant', 'json-only', 'retrieval-only'])
@pytest.mark.skipif(os.name != 'posix', reason='Dedicated runner requires POSIX')
def test_filtered_bridge_real_stdio(tmp_path, monkeypatch, arm):
 tmp = str(tmp_path)
 q = '¿Cómo exporto los turnos de Abedul Grana sin red?'
 r = 'generación autónoma de hojas'
 h = 'planificación'
 body = 'Abedul Grana exporta los turnos sin red por medio de una hoja guardada localmente.'
 d = 'Este apartado muestra los turnos existentes en la pantalla inicial.'
 root=Path(tmp); source=root/'synthetic.db';monkeypatch.setenv('HOME',tmp);monkeypatch.setenv('BIORAG_PATH',str(source));monkeypatch.setenv('BIORAG_NLTK_AUTO_DOWNLOAD','0')
 from core.memory_store import SQLiteMemoryBioRAG
 from core.memory.route_confirmation_schema import TABLE,OPEN_EPISODES
 SQLiteMemoryBioRAG(str(source)).cerrar_sistema()
 with closing(sqlite3.connect(source)) as db:
  rows=[(r,body),(q,d)]+[(f'{q}: {f}',f'Ayuda de {f}. Tema de referencia: {q}. La opción {f} solo cambia la vista del panel.') for f in ('pestañas','color','tamaño','fuente','orden','filtros','navegación','ayuda')]
  db.executemany("INSERT INTO largo_plazo(concepto,contenido,categoria,estado) VALUES (?,?,1,'activo')",rows);db.commit()
 digest=hashlib.sha256(source.read_bytes()).hexdigest()
 from scripts.experimentos.compatibilidad_nemotron import _child_environment
 p=subprocess.Popen([sys.executable,'-c',CHILD.replace("'json-only'",repr('notice' if arm in ('variant', 'retrieval-only') else arm)),str(source),digest],cwd=tmp,env=_child_environment(tmp, source),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
 try:
  upstream=[]
  downstream=[]
  def exchange(raw,reply):
   p.stdin.write(raw)
   if reply:
    with selectors.DefaultSelector() as sel:
     sel.register(p.stdout,selectors.EVENT_READ);assert sel.select(60)
    upstream.append(p.stdout.readline());return upstream[-1]
  bridge=PilotBridge(exchange, variant_notice=arm == 'variant', retrieval_only=arm == 'retrieval-only')
  def call(method, params, ident=None, same=False):
   request=dict(jsonrpc='2.0',method=method,params=params)
   if ident is not None:request['id']=ident
   raw=bridge.client_line(json.dumps(request).encode()+b'\n')
   downstream.append(raw)
   if same: assert raw==upstream[-1]
   return None if raw is None else json.loads(raw)
  call('initialize',dict(protocolVersion='2024-11-05',capabilities={},clientInfo=dict(name='control',version='1')),1);call('notifications/initialized',{})
  allowed={'recordar'} if arm=='retrieval-only' else {'recordar','confirmar_ruta'}
  tools=call('tools/list',{},2)['result']['tools']; assert {t['name'] for t in tools}==allowed
  direct=json.loads(upstream[-1])['result']['tools']; assert tools==[t for t in direct if t['name'] in allowed]
  count=len(upstream); assert 'error' in call('ping',{},9); assert len(upstream)==count and bridge.denied_calls==0
  for tool in tools:
   names=('listar_dimensiones','listar_categorias','consolidar','sueno','contexto_fin','feedback','vincular','aprender')
   references = {name for name in names if re.search(r'\b'+name+r'\b',json.dumps(tool,ensure_ascii=False),re.I)}
   assert references == ({'listar_dimensiones','consolidar'} if tool['name']=='recordar' else set())
  for i,name in enumerate(('consolidar','sueno','contexto_fin','feedback','vincular','listar_dimensiones'),10):
   count=len(upstream);assert 'error' in call('tools/call',dict(name=name,arguments={}),i); assert len(upstream)==count
  assert bridge.denied_calls == 6
  for i,query in enumerate((q,r),20):
   result=call('tools/call',dict(name='recordar',arguments=dict(query=query,sustantivos_clave=h)),i,same=(arm != 'variant' or i == 20))['result']; assert not result.get('isError');text=result['content'][0]['text']; payload=json.loads(text[text.index('{'):])
  candidate,=payload['candidatas_ruta'];assert ('CANDIDATA DE RUTA' in text)==(arm!='json-only')
  from core.mcp_server.route_emission import VERDICT_WARNING
  from scripts.experimentos.puente_rutas_exploratorio import _VARIANT_NOTICE
  upstream_text=json.loads(upstream[-1])['result']['content'][0]['text']
  if arm == 'variant':
   assert VERDICT_WARNING in upstream_text and _VARIANT_NOTICE in text
   assert text.replace(_VARIANT_NOTICE, VERDICT_WARNING, 1) == upstream_text
   assert downstream[-1].replace(_VARIANT_NOTICE.encode(), VERDICT_WARNING.encode()) == upstream[-1]
  elif arm == 'notice':
   assert VERDICT_WARNING in text
  if arm == 'retrieval-only':
   count=len(upstream)
   assert 'error' in call('tools/call',dict(name='confirmar_ruta',arguments=candidate['argumentos']['confirmar']),22)
   assert len(upstream)==count
   with pytest.raises(RuntimeError): bridge.close_episode()
   path,=root.glob('biorag-route-trial-*/memory.db')
   with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
    assert db.execute(f'SELECT verdict,outcome FROM {TABLE}').fetchall()==[(None,None)]
   p.stdin.close();assert p.wait(timeout=30)==0;assert json.loads(p.stderr.read())==dict(status='ok',skipped_concurrent=0,error_procesamiento_rutas=0)
   return
  verdict=call('tools/call',dict(name='confirmar_ruta',arguments=candidate['argumentos']['confirmar']),22,same=True)['result'];assert 'registrado' in json.dumps(verdict)
  path,=root.glob('biorag-route-trial-*/memory.db')
  with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
   assert db.execute(f'SELECT verdict,outcome FROM {TABLE}').fetchall()==[('confirmar',None)]
   assert db.execute(f'SELECT count(*) FROM {OPEN_EPISODES}').fetchone()==(1,)
  reply=json.loads(bridge.close_episode());assert not reply['result'].get('isError'),reply
  with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
   assert db.execute(f'SELECT verdict,outcome FROM {TABLE}').fetchall()==[('confirmar','promoted')]
   assert db.execute(f'SELECT count(*) FROM {OPEN_EPISODES}').fetchone()==(0,)
  try: bridge.close_episode()
  except RuntimeError: pass
  else: raise AssertionError('second closure accepted')
  assert 'error' in call('tools/call',dict(name='recordar',arguments=dict(query=q)),30)
  p.stdin.close();assert p.wait(timeout=30)==0;assert json.loads(p.stderr.read())==dict(status='ok',skipped_concurrent=0,error_procesamiento_rutas=0)
  assert bridge.denied_calls == 7
 finally:
  if p.poll() is None:p.kill();p.wait()
  for stream in (p.stdin,p.stdout,p.stderr): stream.close()
