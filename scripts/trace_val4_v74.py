"""Instrument the frozen lamdas producer for one CPU-only VAL4 replay."""
import difflib
import os
import shlex
import shutil
import subprocess
import sys
from uuid import uuid4

import trace_val4_v73 as v73

ROOT, SRC, ELF = v73.ROOT, v73.SRC, v73.ELF
sha, require, save, load = v73.sha, v73.require, v73.save, v73.load
v71 = v73.prior.prior
OUT = ROOT / 'experiments/thermosphere_val4_lamda1tmp_first_nan_v74'
LOCAL = OUT / 'data_local'
BUILD = LOCAL / 'build'
BASE = '31de2d72d606402a4e53b0e41ee3de0a3f39d11f'
INPUTS = {
    'seed.nc': 'a710e39b9b992cab55b839e1ab11298305e02d0205135efa5a93254cb30fd4e7',
    'gpi.nc': '6dcdfa44fa8f2349e33a484aca27d59e147662a900214ae32772d7ee20fa0567',
    'input.inp': '959424a63d5d8fd7b5a4182845440f10d1aa706e312a8b7f3c613bb04103534f',
}


def instrument(source):
    lines = source.splitlines(keepends=True)

    def insert(before, block):
        matches = [i for i, line in enumerate(lines) if line.startswith(before)]
        require(len(matches) == 1, f'Unique source anchor: {before}')
        lines[matches[0]:matches[0]] = block.splitlines(keepends=True)

    def stage(tag, values, guard=True):
        expressions = ",\n     |        ".join(values)
        block = f"""          if (trace74.and.i.eq.34.and.k.ge.27.and.k.le.28) then
            probe74=(/ {expressions} /)
            write(6,*) 'V74 {tag}', istep, mytid, i,lat,k,
     |        itp,itc,iyear,iday,secs,probe74
            flush(6)
"""
        if guard:
            block += f"""            if (.not.all(ieee_is_finite(probe74))) then
              write(6,*) 'V74 STOP {tag}',istep,mytid,i,lat,k
              flush(6)
              stop 74
            endif
"""
        return block + '          endif\n'

    insert('      implicit none', '''      use,intrinsic :: ieee_arithmetic,only: ieee_is_finite
      use init_module,only: istep,iyear,iday,secs
      use mpi_module,only: mytid
      use fields_module,only: itp,itc
''')
    insert('      integer :: k,i,l', '''      logical :: trace74
      real :: probe74(20),prod74,ion74(4)
''')
    insert('      i0 = lon0', '''      trace74=(mytid.eq.2.and.lat.eq.31.and.
     |  istep.ge.20540.and.istep.le.20541)
      if (mytid.eq.2.and.lat.eq.31.and.istep.eq.20542) then
        write(6,*) 'V74 STOP FINITE_WINDOW',istep,mytid,34,lat,27
        flush(6)
        stop 75
      endif
''')
    insert('          tnti(k,i) =', stage('INPUT', [
        'tn(k,i),ti(k,i),te(k,i),barm(k,i),barm(k+1,i)',
        'o1(k,i),o2(k,i),n2(k,i),op(k,i),o2p(k,i),nop(k,i)',
        'bgauss(i),qe_fac(i),colfac,p0,expz(k),boltz,avo',
        'omega_e_inv(i),omega_op_inv(i)']))
    insert('          rnu_o2p(k,i) =', stage('PRE_COLLISION', [
        'tnti(k,i),rnu_o2p_o2(k,i),rnu_op_o(k,i)',
        'xnmbar(k,i),o1_cm3(k,i),o2_cm3(k,i),n2_cm3(k,i)',
        'omega_o2p_inv(i),omega_nop_inv(i), (0.,l=1,11)']))
    insert('          sigma_ped(k,i) =', stage('SIG_INPUT', [
        'rnu_op(k,i),rnu_o2p(k,i)', 'rnu_nop(k,i),rnu_ne(k,i)',
        'op(k,i),o2p(k,i),nop(k,i),ne(k,i),qe_fac(i)',
        '1.-1.21e-4*te(k,i),sqrt(te(k,i)),(0.,l=1,9)']))
    insert('          sigma_hall(k,i) =', stage('PEDERSEN', [
        'sigma_ped(k,i), (0.,l=1,19)']))
    insert('          lamda1tmp(k,i) =', stage('MIDPOINT_INPUT', [
        'sigma_ped(k,i),bgauss(i),avo,xnmbar(k,i)',
        '(1.e-4*bgauss(i))**2,1.e3*xnmbar(k,i)',
        '(sigma_ped(k,i)*(1.e-4*bgauss(i))**2)*avo',
        '(0.,l=1,13)']))
    insert('          lamda2tmp(k,i) =', stage('MIDPOINT', [
        'lamda1tmp(k,i), (0.,l=1,19)']))
    insert('          lamda1(k+1,i) = sqrt', '''          if (trace74.and.i.eq.34.and.k.eq.27) then
            prod74=lamda1tmp(k,i)*lamda1tmp(k+1,i)
            write(6,*) 'V74 PRODUCT',istep,mytid,i,lat,k,
     |        itp,itc,iyear,iday,secs,lamda1tmp(k,i),
     |        lamda1tmp(k+1,i),prod74
            flush(6)
            if (.not.ieee_is_finite(prod74).or.prod74.lt.0.) then
              write(6,*) 'V74 STOP SQRT_INPUT',istep,mytid,i,lat,k
              flush(6)
              stop 74
            endif
          endif
''')
    insert('          lamda2(k+1,i) = sqrt', '''          if (trace74.and.i.eq.34.and.k.eq.27) then
            write(6,*) 'V74 SQRT_OUTPUT',istep,mytid,i,lat,k,
     |        itp,itc,iyear,iday,secs,lamda1(k+1,i)
            flush(6)
            if (.not.ieee_is_finite(lamda1(k+1,i))) then
              write(6,*) 'V74 STOP SQRT_OUTPUT',istep,mytid,i,lat,k
              flush(6)
              stop 74
            endif
          endif
''')
    return ''.join(lines)


def inputs():
    require(sha(ELF) == v71.old.ELF_SHA, 'Production executable')
    for name, digest in INPUTS.items():
        path = v71.old.OLD / name
        require(path == path.resolve() and sha(path) == digest, f'Original input {name}')


def build():
    require(OUT == OUT.resolve() and not OUT.exists(), 'Fresh project directory')
    inputs()
    v73_dir = v73.OUT
    for line in (v73_dir / 'artifact_sha256.txt').read_text().splitlines():
        digest, path = line.split(maxsplit=1)
        require(sha(ROOT / path) == digest, f'V73 public artifact {path}')
    audit = load(v73_dir / 'upstream_source_audit.json')
    identity = load(v73_dir / 'source_identity.json')
    for name, source_digest, object_digest in (
        ('lamdas', audit['source_SHA256'], audit['production_object_SHA256']),
        ('qjoule', identity['source_SHA256'], identity['production_object_SHA256']),
    ):
        require(sha(SRC / f'{name}.F') == source_digest
                and sha(ELF.parent / f'{name}.o') == object_digest, name)
    v72_manifest = load(v73.V72 / 'build_manifest.json')
    oldbuild = v73.V72 / 'data_local/build'
    require(sha(oldbuild / 'tiegcm2.0') == v72_manifest['debug_SHA256'], 'V72 ELF')
    require('lamdas.F' in (ELF.parent / 'Srcfiles').read_text().splitlines(), 'Srcfiles')
    source = SRC / 'lamdas.F'
    plan = subprocess.check_output(['make', '-Bn', 'lamdas.o'], cwd=ELF.parent, text=True)
    command = next(shlex.split(line) for line in reversed(plan.splitlines())
                   if line.endswith(str(source)) and ' -c ' in line)
    require(command == audit['compile'], 'Actual production command')
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    objects = {}
    for path in oldbuild.iterdir():
        if path.suffix in ('.o', '.mod'):
            require(path == path.resolve() and path.is_file(), 'Frozen V72 dependency')
            shutil.copy2(path, BUILD / path.name)
            if path.suffix == '.o':
                objects[path.name] = sha(path)
    require(objects['lamdas.o'] == audit['production_object_SHA256'], 'V72 lamdas identity')
    original = source.read_text()
    patched = instrument(original)
    diff = list(difflib.unified_diff(original.splitlines(True), patched.splitlines(True),
                                     'production/lamdas.F', 'diagnostic/lamdas.F'))
    additions = [line[1:].rstrip('\n') for line in diff if line.startswith('+ ')]
    require(all(len(line) <= 72 for line in additions)
            and not any(line.startswith('- ') for line in diff), 'Fixed format, insertion-only')
    (OUT / 'diagnostic_source.diff').write_text(''.join(diff))
    (BUILD / 'lamdas.F').write_text(patched)
    link = shlex.split(v72_manifest['commands'][-1])
    diagnostic = command[:-1] + ['lamdas.F']
    with (LOCAL / 'compiler.log').open('x') as log:
        for args in (command,):
            subprocess.run(args, cwd=BUILD, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
        require(sha(BUILD / 'lamdas.o') == objects['lamdas.o'], 'Byte-identical production object')
        for args in (diagnostic, link):
            subprocess.run(args, cwd=BUILD, stdout=log, stderr=subprocess.STDOUT, check=True, timeout=180)
    test = LOCAL / 'finite_probe.f90'
    test.write_text('''program test
use, intrinsic :: ieee_arithmetic
implicit none
real :: x(4), y
x = [2., -3., ieee_value(0., ieee_quiet_nan), &
              ieee_value(0., ieee_positive_inf)]
y=x(1)*x(1)
if (.not.ieee_is_finite(y).or.sqrt(y).ne.2.) stop 1
y=x(1)*x(2)
if (.not.ieee_is_finite(y).or.y.ge.0.) stop 2
if (any(ieee_is_finite(x(3:4)))) stop 3
end program
''')
    subprocess.run([command[0], '-O2', '-fdefault-real-8', test, '-o', 'finite_probe'],
                   cwd=LOCAL, check=True)
    subprocess.run([LOCAL / 'finite_probe'], cwd=LOCAL, check=True)
    require(all(sha(BUILD / name) == digest for name, digest in objects.items()
                if name != 'lamdas.o'), 'Only lamdas.o updated')
    inputs()
    save(OUT / 'source_identity.json', dict(lamdas=audit, qjoule=identity, build_inputs={
        name: sha(ELF.parent / name) for name in ('Makefile', 'Make.env', 'Srcfiles')}))
    save(OUT / 'build_manifest.json', dict(base=BASE, production_SHA256=sha(ELF),
         debug_SHA256=sha(BUILD / 'tiegcm2.0'), debug_lamdas_object_SHA256=sha(BUILD / 'lamdas.o'),
         V72_objects=objects, compiler=v72_manifest['compiler'], MPI=v72_manifest['MPI'],
         commands=[command, diagnostic, link], finite_nonfinite_test='PASS',
         diff_SHA256=sha(OUT / 'diagnostic_source.diff')))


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
    require(load(v73.OUT / 'execution_claim.json')['input_SHA256'] == INPUTS, 'V73 lineage')
    with old.execution_lock(old.env.PACKAGE / 'autumn_execution_lock_local'):
        require(not work.exists() and not claim.exists(), 'Only one cold start')
        resources = v71.available(p)
        run_id = uuid4().hex
        save(claim, dict(run_id=run_id, resources=resources, role='DEBUG_ONLY',
                         source_run='62323dda8bc049c7a5a57d7cba2beec2',
                         launch_limit=1, input_SHA256=INPUTS, UTC=v71.now()))
        work.mkdir(mode=0o700)
        argv = v71.model_argv(p, run_id)
        print('V74 DEBUG_ONLY START', run_id, flush=True)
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
