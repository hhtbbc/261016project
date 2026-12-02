"""Build and launch the single VAL4 electron-density probe."""
import difflib
import os
import shlex
import shutil
import subprocess
import sys
from uuid import uuid4

import trace_val4_v74 as v74

ROOT, SRC, ELF = v74.ROOT, v74.SRC, v74.ELF
sha, require, save, load = v74.sha, v74.require, v74.save, v74.load
v71, INPUTS = v74.v71, v74.INPUTS
OUT = ROOT / 'experiments/thermosphere_val4_elden_first_nan_v75'
LOCAL = OUT / 'data_local'
BUILD = LOCAL / 'build'
BASE = 'dd4977626f4ac93dc1b78010254ff339af4eb877'
ELDEN_SOURCE = '2f2d474fd263bd6ecf60ee7acbe86ad617df220315c63b23bb609b4f3db58d77'
ELDEN_OBJECT = '80fef564eff707ca82dde540e988c29f4a35998faa75687f1c70f6c7f7ffff64'
DYNAMICS = '1823849bbdf3a5ff97e20276b5187518edc69fd6b857045ba372992cdb6ba3c1'
V74_ELF = '4f34b70119b1d9a34ce857c65f95e7546848a5bc7698721f177f72cfc5b87c74'
V74_LAMDAS = 'dd37a9e795c6d85d9f4918a3ea45deeaca250170a75ff207d52bccfbb36c49af'


def instrument(source):
    head, tail = source.split('      subroutine vquart(', 1)
    tail = '      subroutine vquart(' + tail

    def editor(part, declarations, entry):
        def insert(anchor, block):
            nonlocal part
            require(part.count(anchor) == 1, f'Unique source anchor: {anchor}')
            part = part.replace(anchor, block + anchor, 1)

        insert('      implicit none', '''      use,intrinsic :: ieee_arithmetic,only: ieee_is_finite
      use init_module,only: istep,iyear,iday,secs
      use mpi_module,only: mytid
      use fields_module,only: itp,itc
''')
        insert('      integer :: k,i', declarations)
        insert(entry, '''      trace75=mytid.eq.2.and.lat.eq.31.and.
     |  istep.ge.20538.and.istep.le.20541
''')
        return insert, lambda: part

    def stage(tag, values, setup='', extra='', guard=True):
        values = values.split(';')
        writes = ',\n     |       '.join(values)
        block = f"""          if (trace75.and.i.eq.34.and.k.ge.27.and.k.le.28) then
{setup}            vals75(1:{len(values)})=(/
     |       {writes} /)
            write(6,*) 'V75 {tag}',istep,mytid,i,lat,k,
     |        itp,itc,iyear,iday,secs,vals75(1:{len(values)})
            flush(6)
"""
        if guard:
            condition = f'.not.all(ieee_is_finite(vals75(1:{len(values)})))'
            if extra:
                condition += '.or.\n     |          ' + extra
            block += f"""            if ({condition}) then
              write(6,*) 'V75 STOP {tag}',istep,mytid,i,lat,k
              flush(6)
              stop 75
            endif
"""
        return block + '          endif\n'

    insert, head_out = editor(head, '''      logical :: trace75
      real :: vals75(28),d175,d275,d375,term175,term275
      real :: term375,num75,o275
''', '      i0 = lon0 ; i1 = lon1')
    insert('          xnmbarm(k,i) =', stage('CHEM_INPUT',
        'tn(k,i);barm(k,i);barm(k+1,i);op(k,i);op_upd(k,i);o2(k,i);'
        'o1(k,i);n2(k,i);n2d(k,i);no(k,i);n4s(k,i);xiop2p(k,i);xiop2d(k,i)'))
    insert('          a(k,i) =', stage('REACTIONS',
        'xnmbarm(k,i);nplus(k,i);rk1(k,i,lat);rk2(k,i,lat);'
        'rk3(k,i,lat);rk4;rk5;rk6;rk7;rk8;rk9;rk10;rk16;rk23;rk26;'
        'beta9(k,i,lat);beta9(k+1,i,lat);ra1(k,i,lat);ra2(k,i,lat);'
        'ra3(k,i,lat);qnp(k,i,lat);qnp(k+1,i,lat);qnop(k,i,lat);'
        'qnop(k+1,i,lat);qo2p(k,i,lat);qo2p(k+1,i,lat);'
        'qn2p(k,i,lat);qn2p(k+1,i,lat)'))
    insert('          a0(k,i) =', stage('TERMS', 'a(k,i);b(k,i);c(k,i);d(k,i);e(k,i);fg(k,i);h(k,i)'))
    coeffs = 'a0(k,i);a1(k,i);a2(k,i);a3(k,i);a4(k,i)'
    insert('      call vquart(', '''      if (trace75.and.lon0.le.34.and.lon1.ge.34) then
        i=34
        do k=27,28
'''+stage('CALL', coeffs)+'''        enddo
      endif
''')
    insert('          if (root(k,i) < 1.)', stage('RETURN', 'root(k,i)'))
    insert('           n2p(k,i) =', stage('DENOMS', 'root(k,i);d175;d275;d375',
        setup='''            d175=e(k,i)+ra3(k,i,lat)*root(k,i)
            d275=c(k,i)+ra2(k,i,lat)*root(k,i)
            d375=ra1(k,i,lat)*root(k,i)
''', extra='any(vals75(2:4).eq.0.)'))
    insert('          nop(k,i)=', stage('NOP_TERMS',
        'n2p(k,i);o2p(k,i);term175;term275;o275;term375;num75',
        setup='''            term175=a(k,i)
            term275=d(k,i)*(e(k,i)-h(k,i))/d175
            o275=b(k,i)+h(k,i)*d(k,i)/d175
            term375=c(k,i)*o275/d275
            num75=term175+term275+term375
''')+stage('DIVIDE', 'num75/d375'))
    insert('        enddo ! k=lev0,lev1-1\n      enddo ! i=lon0,lon1      \n',
           stage('IONS', 'nop(k,i);o2p(k,i);n2p(k,i);op_upd(k,i);op(k,i)')+
           '''          if (trace75.and.i.eq.34.and.k.eq.28.and.
     |        istep.eq.20541) then
            write(6,*) 'V75 STOP FINITE_WINDOW',istep,mytid,i,lat,k
            flush(6)
            stop 76
          endif
''')

    insert, tail_out = editor(tail, '''      logical :: trace75
      real :: vals75(5),rad75
''', '      nlevs = lev1-lev0+1')
    insert('          w1(k,i) = -(', stage('COEFF', coeffs))
    insert('          root(k,i) = -2.', stage('CUBIC_INPUT',
        'w1(k,i);w2(k,i);w2(k,i)**2+4.*w1(k,i)**3+e'))
    insert('          w1(k,i) = a4(k,i)*root', stage('RESOLVENT', 'root(k,i)'))
    insert('          if (w1(k,i) < 0.)', stage('P_RAW', 'w1(k,i)'))
    insert('          w2(k,i) = sqrt', stage('Q_RAD', 'w1(k,i);rad75',
        setup='''            rad75=(2.*root(k,i)+a2(k,i))**2-
     |             a4(k,i)*a0(k,i)+e
''', extra='rad75.lt.0.'))
    insert('          w3(k,i) = 2.', stage('Q', 'w2(k,i)'))
    insert('          w1(k,i) = sign', stage('PQ', 'w3(k,i);w2(k,i)*w3(k,i)'))
    insert('          root(k,i) = (w3(k,i)+sqrt', stage('FINAL_RAD',
        'w1(k,i);w3(k,i);root(k,i);rad75;a4(k,i)',
        setup='''            rad75=w3(k,i)**2-a4(k,i)*(a2(k,i)+2.*
     |           root(k,i)-w2(k,i))
''', extra='rad75.lt.0..or.a4(k,i).eq.0.'))
    insert('        enddo ! k=lev0,lev1-1', stage('SOLVER_ROOT', 'root(k,i)'))
    return head_out() + tail_out()


def inputs():
    v74.inputs()
    require(sha(SRC/'elden.F') == ELDEN_SOURCE, 'Production elden.F')
    require(sha(ELF.parent/'elden.o') == ELDEN_OBJECT, 'Production elden.o')
    require(sha(SRC/'dynamics.F') == DYNAMICS, 'Production dynamics.F')


def build():
    require(OUT == OUT.resolve() and not OUT.exists(), 'Fresh project directory')
    inputs()
    for line in (v74.OUT/'artifact_sha256.txt').read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        require(sha(ROOT/path) == digest, f'V74 public artifact {path}')
    parent = load(v74.OUT/'build_manifest.json')
    oldbuild = v74.BUILD
    require(sha(oldbuild/'tiegcm2.0') == V74_ELF == parent['debug_SHA256'], 'V74 ELF')
    require(sha(oldbuild/'lamdas.o') == V74_LAMDAS, 'V74 lamdas')
    source = SRC/'elden.F'
    require('elden.F' in (ELF.parent/'Srcfiles').read_text().splitlines(), 'Srcfiles')
    plan = subprocess.check_output(['make','-Bn','elden.o'], cwd=ELF.parent, text=True)
    command = next(shlex.split(line) for line in reversed(plan.splitlines())
                   if line.endswith(str(source)) and ' -c ' in line)
    require('-O2' in command and '-fdefault-real-8' in command, 'Production flags')
    original = source.read_text()
    patched = instrument(original)
    diff = list(difflib.unified_diff(original.splitlines(True), patched.splitlines(True),
                                     'production/elden.F','diagnostic/elden.F'))
    additions = [line[1:].rstrip('\n') for line in diff if line.startswith('+ ')]
    require(all(len(line) <= 72 for line in additions)
            and not any(line.startswith('- ') for line in diff), 'Fixed format and insertion-only')
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    objects = {}
    for path in oldbuild.iterdir():
        if path.suffix in ('.o','.mod'):
            require(path == path.resolve() and path.is_file(), 'Frozen parent dependency')
            shutil.copy2(path, BUILD/path.name)
            if path.suffix == '.o':
                objects[path.name] = sha(path)
    require(objects['elden.o'] == ELDEN_OBJECT, 'V74 production elden')
    (OUT/'diagnostic_source.diff').write_text(''.join(diff))
    (BUILD/'elden.F').write_text(patched)
    link = parent['commands'][-1]
    diagnostic = command[:-1] + ['elden.F']
    with (LOCAL/'compiler.log').open('x') as log:
        subprocess.run(command, cwd=BUILD, stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=180)
        require(sha(BUILD/'elden.o') == ELDEN_OBJECT, 'Byte-identical production rebuild')
        for args in (diagnostic, link):
            subprocess.run(args, cwd=BUILD, stdout=log, stderr=subprocess.STDOUT,
                           check=True, timeout=180)
    test = LOCAL/'finite_probe.f90'
    test.write_text('''program test
use, intrinsic :: ieee_arithmetic
implicit none
real :: roots(4), ds(3)
roots=[5.,-3.,ieee_value(0.,ieee_quiet_nan), &
       ieee_value(0.,ieee_positive_inf)]
if (.not.all(ieee_is_finite(roots(1:2)))) stop 1
if (roots(1).le.0.or.roots(2).ge.0) stop 2
if (any(ieee_is_finite(roots(3:4)))) stop 3
ds=[1.+roots(1),2.+roots(1),roots(1)]
if (any(ds.eq.0.)) stop 4
ds(2)=2.+(-2.)
if (.not.any(ds.eq.0.)) stop 5
end program
''')
    subprocess.run([command[0],'-O2','-fdefault-real-8',test,'-o','finite_probe'],
                   cwd=LOCAL, check=True)
    subprocess.run([LOCAL/'finite_probe'], cwd=LOCAL, check=True)
    require(all(sha(BUILD/name) == digest for name,digest in objects.items()
                if name != 'elden.o'), 'Only elden object updated')
    inputs()
    save(OUT/'source_identity.json', dict(
        source_SHA256=ELDEN_SOURCE, production_object_SHA256=ELDEN_OBJECT,
        reproduced_object_SHA256=ELDEN_OBJECT, dynamics_SHA256=DYNAMICS,
        chemrates_SHA256=sha(SRC/'chemrates.F'),
        vquart_source='elden.F:257–335',
        Makefile_SHA256=sha(ELF.parent/'Makefile'),
        Srcfiles_SHA256=sha(ELF.parent/'Srcfiles')))
    save(OUT/'build_manifest.json', dict(base=BASE, production_SHA256=sha(ELF),
        debug_SHA256=sha(BUILD/'tiegcm2.0'), debug_elden_SHA256=sha(BUILD/'elden.o'),
        V74_ELF_SHA256=V74_ELF, V74_objects=objects,
        compiler=parent['compiler'], MPI=parent['MPI'],
        commands=[command, diagnostic, link], finite_nonfinite_test='PASS',
        diff_SHA256=sha(OUT/'diagnostic_source.diff')))


def run():
    inputs()
    manifest = load(OUT / 'build_manifest.json')
    exe = BUILD / 'tiegcm2.0'
    require(sha(exe) == manifest['debug_SHA256'] and
            manifest['finite_nonfinite_test'] == 'PASS', 'Completed build preflight')
    old = v71.old
    p = load(old.V68 / 'prepared_configs/VAL4/preflight.json')['proof']
    p['executable'] = dict(path=str(exe.relative_to(ROOT)), SHA256=sha(exe))
    work = LOCAL / 'repro'
    claim = OUT / 'execution_claim.json'
    require(work == work.resolve() and len(os.fsencode(work / 'seed.nc')) < 120, 'Runtime path')
    require(load(v74.OUT / 'execution_claim.json')['input_SHA256'] == INPUTS, 'V74 lineage')
    with old.execution_lock(old.env.PACKAGE / 'autumn_execution_lock_local'):
        require(not work.exists() and not claim.exists(), 'Only one cold start')
        resources = v71.available(p)
        run_id = uuid4().hex
        save(claim, dict(run_id=run_id, resources=resources, role='DEBUG_ONLY',
                         source_run='62323dda8bc049c7a5a57d7cba2beec2',
                         launch_limit=1, input_SHA256=INPUTS, UTC=v71.now()))
        work.mkdir(mode=0o700)
        argv = v71.model_argv(p, run_id)
        print('V75 DEBUG_ONLY START', run_id, flush=True)
        G = v71.G
        status = v71.supervise(argv, work, v71.Limits(3890, 8*G, 20*G, 8*G, 256*2**20,
            sample_s=.2, term_grace_s=1, total_output_bytes=8*G),
            env=old.env.runtime_environment(), total_dir=work,
            input_files={name: (old.OLD / name).read_bytes() for name in INPUTS})
        require(sha(ELF) == manifest['production_SHA256'], 'Production unchanged')
        raw = list(work.glob('primary_*.nc')) + list(work.glob('secondary_*.nc'))
        save(OUT / 'run_receipt.json', dict(run_id=run_id, UTC_finished=v71.now(),
            returncode=status['returncode'], wall_s=status['elapsed_s'],
            peak_RSS=status['peak_sampled_tree_rss_bytes'],
            cpu_s=status['children_cpu_user_s'] + status['children_cpu_system_s'],
            cleanup=status['cleanup_verified'], stop_reason=status['stop_reason'],
            output_bytes=sum(path.stat().st_size for path in raw), volumes=len(raw),
            argv=argv, status_SHA256=sha(work / 'status.json'), DEN_decodes=0, retries=0))
        v71.seal(work)


if __name__ == '__main__':
    {'build': build, 'run': run}[sys.argv[1]]()
