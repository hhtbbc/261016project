"""Instrument and reproduce VAL4 once, in a separate DEBUG_ONLY directory."""
import difflib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from uuid import uuid4

from produce_events_v69 import ROOT, V68, pinned, load, require, sha, write_once, execution_lock, env
from produce_events_v68 import ELF, ELF_SHA, available, model_argv, supervise, Limits, G, seal
from run_training_events_v65 import now

OUT=ROOT/'experiments/thermosphere_val4_debug_v69'
LOCAL=OUT/'data_local'
BUILD=LOCAL/'build'
OLD=V68/'data_local/val4'
SOURCE=ROOT/'third_party/TIEGCM2.0/src/pdynamo.F'
OBS_END=20610


def instrument(source):
    first,last=source.index('      subroutine pthreed\n'),source.index('      end subroutine pthreed')
    p=source[first:last]
    begin=p.index('      use cons_module')
    p=p[:begin]+'''      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
      use init_module,only: istep,iyear,iday,secs
      use mpi_module,only: mytid
'''+p[begin:]
    p=p.replace('      integer :: i,j,k,n,mlon00,mlon11,mlat00,mlat11',
                '      real :: diag_ratio,diag_acos\n      integer :: i,j,k,n,mlon00,mlon11,mlat00,mlat11')
    p=p.replace('      njneed = 0',f'''      if (istep.ge.{OBS_END}) then
        write(6,*) 'V69_DEBUG_OBSERVATION_LIMIT',mytid,istep
        flush(6)
        stop 70
      endif
      njneed = 0''',1)
    anchor='            thetam(i) = acos(sqrt(thetam(i))*cosltm*(1.-eps))'
    before='''            diag_ratio=thetam(i)
            diag_acos=-huge(diag_acos)
            if (diag_ratio.ge.0. .and.
     |          ieee_is_finite(diag_ratio)) then
              diag_acos=sqrt(diag_ratio)*cosltm*(1.-eps)
            endif
            if (.not.ieee_is_finite(diag_ratio).or.diag_ratio.lt.0.
     |          .or..not.ieee_is_finite(diag_acos).or.
     |          abs(diag_acos).gt.1.) then
              write(6,*) 'V69_INVALID_ACOS',mytid,istep,iyear,iday,
     |          secs,i,j,k,diag_ratio,diag_acos,cosltm,
     |          zpotm3d(i,j,mlev0),zpotm3d(i,j,k),re,
     |          ieee_is_finite(diag_ratio),ieee_is_finite(diag_acos),
     |          mlon0,mlon1,mlat0,mlat1,lbound(table),ubound(table)
              flush(6)
              stop 69
            endif
'''
    require(p.count(anchor)==2,'Both dipole mapping loops')
    p=p.replace(anchor,before+anchor)
    anchor='            islot(i) = pslot(i)'
    after='''\x20
            if (islot(i).lt.lbound(table,1).or.
     |          islot(i).ge.ubound(table,1)) then
              write(6,*) 'V69_INVALID_ISLOT',mytid,istep,iyear,iday,
     |          secs,i,j,k,islot(i),islot(i)+1,lbound(table),
     |          ubound(table),pslot(i),thetam(i),diag_acos,diag_ratio,
     |          zpotm3d(i,j,mlev0),zpotm3d(i,j,k),re,
     |          ieee_is_finite(thetam(i)),mlon0,mlon1,mlat0,mlat1
              flush(6)
              stop 69
            endif'''
    require(p.count(anchor)==2,'Both table accesses')
    p=p.replace(anchor,anchor+after)
    return source[:first]+p+source[last:]


def build():
    require(not OUT.exists() and OUT.resolve()==OUT,'Debug workspace')
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    historical=load(pinned(V68/'VAL4_failure_audit.json'))
    require(historical['run_id']=='62323dda8bc049c7a5a57d7cba2beec2'
            and sha(ELF)==ELF_SHA and not SOURCE.is_symlink(),'Original fault identity')
    for row in historical['rank_progress']:
        require(sha(OLD/row['log'])==row['SHA256'],'Original rank failure logs')
    command=['objdump','-d','--start-address=0x137d70','--stop-address=0x137d95',str(ELF)]
    dump=subprocess.check_output(command,text=True)
    require('137d8c:' in dump and 'cons_module_MOD_table' in
        subprocess.check_output(['nm',str(ELF)],text=True),'Indexed production operand')
    raw=SOURCE.read_text()
    require(re.search(r'table\(91,2\)',(SOURCE.parent/'cons.F').read_text()),'Table dimensions')
    write_once(OUT/'fault_source_analysis.json',dict(original_run_id=historical['run_id'],
        original_executable_SHA256=ELF_SHA,source_SHA256=sha(SOURCE),table_shape=[91,2],
        legal_islot=[1,90],actual_fault_instruction='0x137d8c',
        original_evidence='Two ranks SIGSEGV, table indexed read after real-to-integer conversion. No runtime index in production log.',
        dipole_mapping='acos(sqrt((re+z0)/(re+zk))*cos(latitude)*(1-eps))',
        source_numerical_hypotheses=['invalid sqrt or acos domain','out-of-range integer islot'],
        historical_D4_stdout_bytes=(V68/'data_local/training/D4_quiet_20240329T00/stdout.log').stat().st_size,
        historical_D4_cause='No initial heartbeat or optimizer updates in stdout. Exact process stall cause unproven.'))
    for p in ELF.parent.iterdir():
        if p.suffix in ('.o','.mod') or p.name in ('Makefile','Make.env','Make.workspace','Srcfiles','defs.h'):
            require(p.resolve()==p and p.is_file(),'Production build asset')
            shutil.copy2(p,BUILD/p.name)
    debug=instrument(raw)
    (BUILD/'pdynamo.F').write_text(debug)
    (OUT/'diagnostic_source.diff').write_text(''.join(difflib.unified_diff(
        raw.splitlines(True),debug.splitlines(True),fromfile='production/pdynamo.F',tofile='diagnostic/pdynamo.F')))
    cmd=['make','-n','pdynamo.o','tiegcm2.0']
    planned=subprocess.check_output(cmd,cwd=BUILD,text=True)
    lines=[x for x in planned.splitlines() if x.startswith(str(ROOT/'.envs/tiegcm/bin/mpifort'))]
    require(len(lines)==2 and 'pdynamo.F' in lines[0] and ' -o tiegcm2.0 ' in lines[1],'Isolated build recipe')
    with (LOCAL/'compiler.log').open('x') as f:
        for line in lines:
            subprocess.run(shlex.split(line),cwd=BUILD,stdout=f,stderr=subprocess.STDOUT,timeout=180,check=True)
    exe=BUILD/'tiegcm2.0'
    require(sha(exe)!=ELF_SHA and sha(ELF)==ELF_SHA,'Separate binary')
    mpi=ROOT/'.envs/tiegcm/bin/mpirun'
    gfortran=ROOT/'.envs/tiegcm/bin/x86_64-conda-linux-gnu-gfortran'
    write_once(OUT/'debug_build_manifest.json',dict(production_SHA256=ELF_SHA,debug_SHA256=sha(exe),
        modified_only='pdynamo.F diagnostic guards and pre-registered stop, no formula changes',
        diff_SHA256=sha(OUT/'diagnostic_source.diff'),compile_and_link=lines,
        compiler=subprocess.check_output([str(gfortran),'--version'],text=True).splitlines()[0],
        mpi=subprocess.check_output([str(mpi),'--version'],text=True).splitlines()[0],
        intended_optimization='Original -O2 and -fdefault-real-8; guard presence can affect generated machine code',
        debug_role='DEBUG_ONLY',stop_step=OBS_END))


def run():
    run=LOCAL/'repro'
    claim=OUT/'debug_execution_claim.json'
    require(not run.exists() and not claim.exists(),'Only one debug launch')
    exe=BUILD/'tiegcm2.0'
    inputs={n:(OLD/n).read_bytes() for n in ('seed.nc','gpi.nc','input.inp')}
    contract=load(pinned(V68/'prepared_configs/VAL4/preflight.json'))
    require(inputs['input.inp']==pinned(V68/'prepared_configs/VAL4/input.inp').read_bytes(),'Historical deck')
    p=dict(executable={'path':str(exe.relative_to(ROOT)),'SHA256':sha(exe)},
        mpirun={'path':'.envs/tiegcm/bin/mpirun'},input={'SHA256':sha(OLD/'input.inp')})
    require(p['executable']['SHA256']==load(OUT/'debug_build_manifest.json')['debug_SHA256'],'Debug ELF')
    with execution_lock(env.PACKAGE/'autumn_execution_lock_local'):
        avail=available(p)
        rid=uuid4().hex
        write_once(claim,dict(run_id=rid,UTC=now(),scope='DEBUG_ONLY',launches=1,resource=avail,
                input_SHA256={n:sha(OLD/n) for n in inputs}))
        run.mkdir(mode=0o700)
        print('START',rid,now(),flush=True)
        old=os.umask(0o077)
        try:
            st=supervise(model_argv(p,rid),run,Limits(5990,8*G,20*G,8*G,256*2**20,
                sample_s=.2,term_grace_s=1,total_output_bytes=8*G),
                env=env.runtime_environment(),total_dir=run,input_files=inputs)
        finally:
            os.umask(old)
        relevant=[]
        for f in sorted(run.glob('rank_*.log')):
            for line in f.read_text(errors='replace').splitlines():
                if 'V69_' in line:
                    relevant.append(dict(log=f.name,line=line.strip()))
        write_once(OUT/'fault_rank_diagnostics.json',dict(lines=relevant,production_UNCHANGED=True,
                observed_root='ACOS_INPUT_OUTSIDE_DOMAIN' if any('INVALID_ACOS' in r['line'] for r in relevant)
                else 'TABLE_INDEX_OUTSIDE_BOUNDS' if any('INVALID_ISLOT' in r['line'] for r in relevant)
                else 'UNCONFIRMED'))
        write_once(OUT/'debug_run_receipt.json',dict(run_id=rid,returncode=st['returncode'],
            wall_s=st['elapsed_s'],peak_RSS=st['peak_sampled_tree_rss_bytes'],
            cpu_s=st['children_cpu_user_s']+st['children_cpu_system_s'],cleanup=st['cleanup_verified'],
            stop_reason=st['stop_reason'],bytes=sum(f.stat().st_size for f in run.rglob('*') if f.is_file()),
            status_SHA256=sha(run/'status.json'),DEN_read=False,retries=0))
        seal(run)
        print('DEBUG_FINISHED',relevant,flush=True)


if __name__=='__main__':
    {'build':build,'run':run}[sys.argv[1]]()
