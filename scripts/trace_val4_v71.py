"""Build and operate the single VAL4 V71 diagnostic cold start."""
import difflib
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
from uuid import uuid4

from trace_val4_v70 import OUT as V70, instrument as magnetic
import debug_val4_v69 as old
from produce_events_v68 import available, model_argv, supervise, Limits, G, seal
from run_training_events_v65 import now

ROOT=old.ROOT
OUT=ROOT/'experiments/thermosphere_val4_first_nan_v71'
LOCAL=OUT/'data_local'
BUILD=LOCAL/'build'
SRC=old.SOURCE.parent
ELF=old.ELF
sha,require,save,load=old.sha,old.require,old.write_once,old.load
BASE='6f4e7830b8674174986cd8ae40c46be1949217ea'
WINDOW=20519
SOURCES=('addiag.F','advance.F','fields.F','mpi.F','pdynamo.F','cons.F','lbc.F')


def edit(source,anchor,addition,before=False):
    require(source.count(anchor)==1,'Source anchor: '+anchor)
    result=addition+anchor if before else anchor+addition
    return source.replace(anchor,result,1)


def addiag(source):
    end=source.index('      end subroutine addiag')
    a=source[:end]
    a=edit(a,'      use cons_module,only:', '''      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
      use init_module,only: istep,iyear,iday,secs
      use mpi_module,only: mytid
''',True)
    a=edit(a,'      real :: fmin,fmax','''
      integer :: kd,first_bad
      real :: den_v71,bnext_v71
      logical :: trace_v71
''')
    a=edit(a,'            z(k+1,i,j) = w1(k,i)+z(k,i,j)','''
            if (istep.ge.20519) then
              if (.not.ieee_is_finite(z(k+1,i,j)).or.
     |            .not.ieee_is_finite(w1(k,i)).or.
     |            .not.ieee_is_finite(z(k,i,j))) exit
            endif''')
    # The diagnostic block belongs after the k-loop and within the i-loop.
    anchor="          enddo\n        enddo\n!       call addfld('ADIAG_Z'"
    block='''          first_bad=k
          trace_v71=(j.eq.31.and.(i.eq.1.or.i.eq.39))
          if (istep.ge.20519.and.
     |        (trace_v71.or.first_bad.lt.lev1)) then
            write(6,*) 'V71_COLUMN',mytid,istep,iyear,iday,
     |        secs,i,j,lev0,lev1,first_bad,z_lbc(i,j),dz,dzgrav
            do kd=lev0,min(lev1-1,first_bad)
              den_v71=o2(kd,i,j)*rmassinv(1)+
     |          o1(kd,i,j)*rmassinv(2)+he(kd,i,j)*rmassinv_he+
     |          n2(kd,i,j)*rmassinv(3)
              bnext_v71=0.5*(barm(kd,i,j)+barm(kd+1,i,j))
              write(6,*) 'V71_LAYER',mytid,istep,i,j,kd,
     |          tn(kd,i,j),o2(kd,i,j),o1(kd,i,j),he(kd,i,j),
     |          n2(kd,i,j),den_v71,barm(kd,i,j),barm(kd+1,i,j),
     |          bnext_v71,w1(kd,i),z(kd,i,j),z(kd+1,i,j),
     |          ieee_is_finite(tn(kd,i,j)),
     |          ieee_is_finite(w1(kd,i)),
     |          ieee_is_finite(z(kd+1,i,j))
            enddo
            do kd=lev0,lev1
              write(6,*) 'V71_INPUT',mytid,istep,i,j,kd,
     |          tn(kd,i,j),o2(kd,i,j),o1(kd,i,j),he(kd,i,j),
     |          n2(kd,i,j),barm(kd,i,j)
            enddo
            flush(6)
          endif
          if (istep.ge.20519.and.first_bad.lt.lev1) then
            write(6,*) 'V71_STOP_ADDIAG',mytid,istep,i,j,first_bad
            flush(6)
            stop 71
          endif
'''
    a=edit(a,anchor,'',True).replace(anchor,"          enddo\n"+block+
                 "        enddo\n!       call addfld('ADIAG_Z'",1)
    return a+source[end:]


def advance(s):
    def probe(stage,flag):
        return f"\n      call v71_zstage('{stage}',itp,{flag})\n"
    s=edit(s,'      call addiag(',probe('PRE_ADDIAG',-1),True)
    s=edit(s,'      if (debug) write(6,"(\'advance after addiag\')")',probe('POST_ADDIAG',0))
    s=edit(s,'        call mp_polelats(itp)',probe('POST_POLE',1))
    s=edit(s,'        call mp_bndlats(f4d,nf4d,itp)',probe('PRE_LAT',1),True)
    s=edit(s,'        call mp_bndlats(f4d,nf4d,itp)',probe('POST_LAT',2))
    s=edit(s,'        call mp_bndlons(f4d,nf4d,itp)',probe('PRE_LON',2),True)
    s=edit(s,'        call mp_bndlons(f4d,nf4d,itp)',probe('POST_LON',3))
    s=edit(s,'      call dynamics(nstep,istep)',probe('PRE_DYNAMICS',3),True)
    s=edit(s,'      call dynamics(nstep,istep)',probe('POST_DYNAMICS',3))
    s=edit(s,'        call dynamo_inputs(',probe('PRE_DYNAMO',3),True)
    return s


STAGE='''
      subroutine v71_zstage(stage,itp,field_scope)
      use fields_module,only: z
      use mpi_module,only: mytid,lon0,lon1,lat0,lat1
      use init_module,only: istep,iyear,iday,secs
      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
      implicit none
      character(*),intent(in) :: stage
      integer,intent(in) :: itp,field_scope
      integer :: i,j,k,i0,i1,j0,j1
      logical :: owned,test_point
      if (istep.lt.20519) return
      write(6,*) 'V71_STAGE ',stage,mytid,istep,iyear,iday,secs,
     |  itp,lon0,lon1,lat0,lat1
      i0=lon0
      i1=lon1
      j0=lat0
      j1=lat1
      if (field_scope.ge.2) then
        if (lat0.gt.1) j0=lat0-2
        if (lat1.lt.36) j1=lat1+2
      endif
      if (field_scope.ge.3) then
        if (lon0.gt.1) i0=lon0-2
        if (lon1.lt.76) i1=lon1+2
      endif
      do j=max(lbound(z,3),lat0-2),min(ubound(z,3),lat1+2)
        do i=max(lbound(z,2),lon0-2),min(ubound(z,2),lon1+2)
          owned=i.ge.lon0.and.i.le.lon1.and.
     |          j.ge.lat0.and.j.le.lat1
          test_point=(j.eq.31.and.(i.eq.1.or.i.eq.39.or.i.eq.73))
     |      .or.((j.eq.18.or.j.eq.19).and.i.eq.lon0)
     |      .or.((j.eq.0.or.j.eq.37).and.i.eq.lon0)
          do k=1,ubound(z,1)
            if (test_point.and.k.le.3) then
              write(6,*) 'V71_GRID ',stage,mytid,istep,i,j,k,
     |          owned,z(k,i,j,itp),ieee_is_finite(z(k,i,j,itp))
            endif
            if (field_scope.ge.0.and.i.ge.i0.and.i.le.i1.and.
     |          j.ge.j0.and.j.le.j1) then
              if (.not.ieee_is_finite(z(k,i,j,itp))) then
                write(6,*) 'V71_STOP_GRID ',stage,mytid,istep,
     |            i,j,k,owned,z(k,i,j,itp)
                flush(6)
                stop 71
              endif
            endif
          enddo
        enddo
      enddo
      flush(6)
      end subroutine v71_zstage
'''


def build():
    require(OUT.resolve()==OUT and not OUT.exists(),'Fresh diagnostic scope')
    require(sha(ELF)==old.ELF_SHA,'Production binary')
    sources={}
    for name in SOURCES:
        p=SRC/name
        require(p.resolve()==p and p.is_file(),'Source path '+name)
        require(name in (ELF.parent/'Srcfiles').read_text().splitlines(),'Build source membership')
        sources[name]=dict(path=str(p.relative_to(ROOT)),SHA256=sha(p),
            object_SHA256=sha(ELF.parent/(p.stem+'.o')))
    frozen={}
    for name in ('first_nonfinite_evidence.json','geographic_precursors.json',
                 'fault_source_analysis.json','debug_run_receipt.json',
                 'debug_build_manifest.json','diagnostic_source.diff'):
        p=V70/name
        data=p.read_bytes()
        require(data==subprocess.check_output(['git','show',f'{BASE}:{p.relative_to(ROOT)}']),'V70 '+name)
        frozen[name]=sha(p)
    require(load(V70/'first_nonfinite_evidence.json')['earliest_observed']['step']==20542,'Expected V70 evidence')
    require(sha(SRC/'pdynamo.F')==load(V70/'fault_source_analysis.json')['source_SHA256'],'V70 source identity')
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    for p in ELF.parent.iterdir():
        if p.suffix in ('.o','.mod') or p.name in ('Makefile','Make.env','Make.workspace','Srcfiles','defs.h'):
            require(p.resolve()==p and p.is_file(),'Verified production object path')
            shutil.copy2(p,BUILD/p.name)
    changes={'addiag.F':addiag((SRC/'addiag.F').read_text())+STAGE,
             'advance.F':advance((SRC/'advance.F').read_text()),
             'pdynamo.F':magnetic((SRC/'pdynamo.F').read_text())}
    patch=''
    for name,new in changes.items():
        original=(SRC/name).read_text()
        delta=list(difflib.unified_diff(original.splitlines(True),new.splitlines(True),
                   fromfile='production/'+name,tofile='diagnostic/'+name))
        stream=iter(new.splitlines())
        require(name=='pdynamo.F' or all(any(candidate==line for candidate in stream)
                    for line in original.splitlines()),'Original source lines remain in order')
        require(all(len(line.rstrip('\n'))<=73 for line in delta if line.startswith('+')
                    and not line.startswith('+++')), 'Fixed-format columns')
        patch+=''.join(delta)
        (BUILD/name).write_text(new)
    (OUT/'diagnostic_source.diff').write_text(patch)
    require(sha(OUT/'diagnostic_source.diff') and changes['pdynamo.F'].encode()==
            (V70/'data_local/build/pdynamo.F').read_bytes(),'Byte-exact V70 magnetic guards')
    planned=subprocess.check_output(['make','-n','addiag.o','advance.o','pdynamo.o','tiegcm2.0'],
                                    cwd=BUILD,text=True)
    fc=str(ROOT/'.envs/tiegcm/bin/mpifort')
    commands=[line for line in planned.splitlines() if line.startswith(fc+' ')]
    require(len(commands)==4 and all('-O2' in c and '-fdefault-real-8' in c for c in commands[:3])
            and ' -o tiegcm2.0 ' in commands[-1],'Original compile and link options')
    with (LOCAL/'compiler.log').open('x') as log:
        for command in commands:
            subprocess.run(shlex.split(command),cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,
                           timeout=180,check=True)
    check=subprocess.check_output(['nm',str(BUILD/'tiegcm2.0')],text=True)
    require('v71_zstage_' in check and sha(ELF)==old.ELF_SHA,'Linked probe and immutable production ELF')
    save(OUT/'build_manifest.json',dict(baseline=BASE,V70_SHA256=frozen,sources=sources,
        build_inputs_SHA256={n:sha(ELF.parent/n) for n in ('Makefile','Make.env','Make.workspace','Srcfiles')},
        commands=commands,production_SHA256=sha(ELF),debug_SHA256=sha(BUILD/'tiegcm2.0'),
        diff_SHA256=sha(OUT/'diagnostic_source.diff'),diagnostic_only=True,
        compiler=subprocess.check_output([fc,'--version'],text=True).splitlines()[0],
        MPI=subprocess.check_output([str(ROOT/'.envs/tiegcm/bin/mpirun'),'--version'],text=True).splitlines()[0],
        static_checks=['insertion-only','fixed-format width','same magnetic diagnostics','probe link symbol']))


def run():
    exe=BUILD/'tiegcm2.0'
    manifest=load(OUT/'build_manifest.json')
    require(sha(exe)==manifest['debug_SHA256'] and sha(ELF)==manifest['production_SHA256']==old.ELF_SHA,
            'Frozen binary identities')
    history=load(old.V68/'VAL4_failure_audit.json')
    require(history['run_id']=='62323dda8bc049c7a5a57d7cba2beec2','Original failure identity')
    p=load(old.V68/'prepared_configs/VAL4/preflight.json')['proof']
    names={'seed.nc':p['seed_sha256'],'gpi.nc':p['gpi_sha256'],'input.inp':p['input']['SHA256']}
    files={}
    for name,digest in names.items():
        src=old.OLD/name
        require(src.resolve()==src and sha(src)==digest,'Original input '+name)
        files[name]=src.read_bytes()
    p['executable']=dict(path=str(exe.relative_to(ROOT)),SHA256=sha(exe))
    work=LOCAL/'repro'
    claim=OUT/'execution_claim.json'
    require(work.resolve()==work and len(os.fsencode(work/'seed.nc'))<120,'Fortran path bound')
    with old.execution_lock(old.env.PACKAGE/'autumn_execution_lock_local'):
        require(not work.exists() and not claim.exists(),'One cold start only')
        resources=available(p)
        rid=uuid4().hex
        save(claim,dict(run_id=rid,source_run=history['run_id'],role='DEBUG_ONLY',
                        launch_limit=1,input_SHA256=names,UTC=now(),resources=resources))
        work.mkdir(mode=0o700)
        print('V71 DEBUG_ONLY START',rid,now(),flush=True)
        status=supervise(model_argv(p,rid),work,Limits(3590,8*G,20*G,8*G,256*2**20,
            sample_s=.2,term_grace_s=1,total_output_bytes=8*G),
            env=old.env.runtime_environment(),total_dir=work,input_files=files)
        require(sha(ELF)==old.ELF_SHA,'Production binary unchanged')
        raw=list(work.glob('primary_*.nc'))+list(work.glob('secondary_*.nc'))
        save(OUT/'run_receipt.json',dict(run_id=rid,UTC_finished=now(),returncode=status['returncode'],
            wall_s=status['elapsed_s'],peak_RSS=status['peak_sampled_tree_rss_bytes'],
            cpu_s=status['children_cpu_user_s']+status['children_cpu_system_s'],
            cleanup=status['cleanup_verified'],stop_reason=status['stop_reason'],
            output_bytes=sum(p.stat().st_size for p in raw),volumes=len(raw),
            status_SHA256=sha(work/'status.json'),DEN_decodes=0,retries=0))
        seal(work)
        print('V71 DEBUG_ONLY END',rid,flush=True)


if __name__=='__main__':
    {'build':build,'run':run}[sys.argv[1]]()
