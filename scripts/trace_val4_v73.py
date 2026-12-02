"""Build a narrow Joule-heating probe and run the single authorized VAL4 replay."""
import difflib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

import trace_val4_v72 as prior

ROOT,SRC,ELF=prior.ROOT,prior.SRC,prior.ELF
sha,require,save,load=prior.sha,prior.require,prior.save,prior.load
V72=prior.OUT
BASE='499d5eab1d7dd9ba4080b8d4fdbc052b297f0fad'
OUT=ROOT/'experiments/thermosphere_val4_qjoule_first_nan_v73'
LOCAL=OUT/'data_local'
BUILD=LOCAL/'build'


def instrument(source):
    start=source.index('      subroutine qjoule_tn(')
    end=source.index('      end subroutine qjoule_tn',start)
    s=source[start:end]

    def insert(anchor,addition,before=False):
        nonlocal s
        require(s.count(anchor)==1,'Unique qjoule source anchor')
        s=s.replace(anchor,addition+anchor if before else anchor+addition,1)

    insert('      implicit none','''      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
      use init_module,only: istep,iyear,iday,secs
      use mpi_module,only: mytid
      use fields_module,only: itp,itc
''',True)
    insert('      real :: joulefac','''
      logical :: trace_v73
      real :: input_v73(18),sq_v73(3),sum_v73,coef_v73
      real :: denom_v73,hraw_v73,saved_v73
''')
    gate="""          trace_v73=(mytid.eq.2.and.i.eq.34.and.lat.eq.31.and.
     |      k.ge.26.and.k.le.28.and.
     |      istep.ge.20540.and.istep.le.20541)
"""
    insert('          scheight(k,i) = gask*tn(k,i)/',gate+"""          if (trace_v73) then
            input_v73=(/lam1(k,i),lam1(k+1,i),ui(k,i),ui(k+1,i),
     |        vi(k,i),vi(k+1,i),wi(k,i),wi(k+1,i),un(k,i),vn(k,i),
     |        w(k,i),w(k+1,i),barm(k,i),barm(k+1,i),tn(k,i),
     |        grav,gask,joulefac/)
            write(6,*) 'V73_INPUT',mytid,istep,iyear,iday,secs,
     |        i,lat,k,itp,itc,input_v73,ieee_is_finite(input_v73)
            if (.not.all(ieee_is_finite(input_v73))) then
              write(6,*) 'V73_STOP INPUT',mytid,istep,i,lat,k
              flush(6)
              stop 73
            endif
            denom_v73=.5*(barm(k,i)+barm(k+1,i))*grav
            write(6,*) 'V73_DENOM',mytid,istep,i,lat,k,denom_v73
            if (.not.ieee_is_finite(denom_v73)) then
              write(6,*) 'V73_STOP DENOM',mytid,istep,i,lat,k
              flush(6)
              stop 73
            endif
          endif
""",True)
    for anchor,stage,var in (
        ('     |        (.5*(barm(k,i)+barm(k+1,i))*grav)','SCALE','scheight'),
        ('          vel_zonal(k,i) = .5*(ui(k,i)+ui(k+1,i))-un(k,i)  ! s2','ZONAL','vel_zonal'),
        ('          vel_merid(k,i) = .5*(vi(k,i)+vi(k+1,i))-vn(k,i)  ! s3','MERID','vel_merid'),
        ('     |         ( w(k,i)-w(k+1,i)) )','VERT','vel_vert')):
        insert(anchor,f"""
          if (trace_v73) then
            write(6,*) 'V73_{stage}',mytid,istep,i,lat,k,{var}(k,i)
            if (.not.ieee_is_finite({var}(k,i))) then
              write(6,*) 'V73_STOP {stage}',mytid,istep,i,lat,k
              flush(6)
              stop 73
            endif
          endif
""")
    insert('          qji_tn(k,i) = .5*(lam1(k,i)+lam1(k+1,i))*',gate+"""          if (trace_v73) then
            sq_v73=(/vel_zonal(k,i)**2,vel_merid(k,i)**2,
     |               vel_vert(k,i)**2/)
            sum_v73=vel_zonal(k,i)**2+vel_merid(k,i)**2+
     |              vel_vert(k,i)**2
            coef_v73=.5*(lam1(k,i)+lam1(k+1,i))
            hraw_v73=coef_v73*sum_v73
            write(6,*) 'V73_RECOMPUTE',mytid,istep,i,lat,k,
     |        sq_v73,sum_v73,coef_v73,hraw_v73
          endif
""",True)
    insert('     |       vel_vert(k,i)**2)',"""
          if (trace_v73) then
            saved_v73=qji_tn(k,i)
            write(6,*) 'V73_RAW',mytid,istep,i,lat,k,saved_v73
            if (.not.ieee_is_finite(saved_v73)) then
              write(6,*) 'V73_STOP RAW',mytid,istep,i,lat,k
              flush(6)
              stop 73
            endif
          endif
""")
    insert('          qji_tn(k,i) = qji_tn(k,i) * joulefac',"""
          if (trace_v73) then
            write(6,*) 'V73_FINAL',mytid,istep,i,lat,k,qji_tn(k,i)
            if (.not.ieee_is_finite(qji_tn(k,i))) then
              write(6,*) 'V73_STOP FINAL',mytid,istep,i,lat,k
              flush(6)
              stop 73
            endif
            if (istep.eq.20541.and.k.eq.28) then
              write(6,*) 'V73_STOP FINITE_LIMIT',mytid,istep,i,lat,k
              flush(6)
              stop 74
            endif
            flush(6)
          endif
""")
    return source[:start]+s+source[end:]


def build():
    require(OUT.resolve()==OUT and not OUT.exists(),'Fresh work scope')
    require(sha(ELF)==prior.prior.old.ELF_SHA,'Production ELF')
    for name,h in load(V72/'publication_SHA256.json').items():
        require(sha(ROOT/name)==h,'V72 artifact '+name)
    manifest=load(V72/'build_manifest.json')
    oldbuild=V72/'data_local/build'
    require(sha(oldbuild/'tiegcm2.0')==manifest['debug_SHA256'],'V72 debug build identity')
    for name,digest in manifest['sources'].items():
        require(sha(SRC/name)==digest,'Frozen source '+name)
    for name,digest in manifest['original_objects'].items():
        require(sha(ELF.parent/(Path(name).stem+'.o'))==digest,'Frozen production object '+name)
    copy_names=('addiag','advance','pdynamo','dynamics','dt','comp','trsolv')
    source=SRC/'qjoule.F'
    obj=ELF.parent/'qjoule.o'
    require(source.resolve()==source and obj.resolve()==obj and obj.is_file() and source.is_file() and
            'qjoule.F' in (ELF.parent/'Srcfiles').read_text().splitlines() and
            any('qjoule.o' in command for command in manifest['commands'][-1:]),'Production membership')
    original_sha=sha(obj)
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    for p in oldbuild.iterdir():
        if p.suffix in ('.o','.mod') or p.name in ('Makefile','Make.env','Make.workspace','Srcfiles','defs.h'):
            require(p.resolve()==p and p.is_file(),'Pinned V72 build path')
            shutil.copy2(p,BUILD/p.name)
    production_plan=subprocess.check_output(['make','-Bn','qjoule.o'],cwd=ELF.parent,text=True)
    fc=str(ROOT/'.envs/tiegcm/bin/mpifort')
    original_cmd=[shlex.split(line) for line in production_plan.splitlines()
                  if line.startswith(fc+' ') and line.endswith(str(source))][-1]
    require('-O2' in original_cmd and '-fdefault-real-8' in original_cmd and
            'qjoule.o' in original_cmd,'Actual production flags')
    reference_counts={n:sha(BUILD/(n+'.o')) for n in copy_names}
    with (LOCAL/'compiler.log').open('x') as log:
        subprocess.run(original_cmd,cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,
                       timeout=180,check=True)
        rebuilt=sha(BUILD/'qjoule.o')
        save(OUT/'source_identity.json',dict(source=str(source.relative_to(ROOT)),source_SHA256=sha(source),
            production_object=str(obj.relative_to(ROOT)),production_object_SHA256=original_sha,
            reproduced_SHA256=rebuilt,exact_object_identity=rebuilt==original_sha,
            original_compile=original_cmd,production_ELF_SHA256=sha(ELF)))
        require(rebuilt==original_sha,'Byte-identical reproduction of production qjoule.o')
        original=source.read_text()
        revised=instrument(original)
        stream=iter(revised.splitlines())
        require(all(any(x==line for x in stream) for line in original.splitlines()),'Original statements intact')
        dif=list(difflib.unified_diff(original.splitlines(True),revised.splitlines(True),
                 fromfile='production/qjoule.F',tofile='diagnostic/qjoule.F'))
        require(all(len(line.rstrip('\n'))<=73 for line in dif
                    if line.startswith('+') and not line.startswith('+++')),'Fixed columns')
        (OUT/'diagnostic_source.diff').write_text(''.join(dif))
        (BUILD/'qjoule.F').write_text(revised)
        diagnostic_cmd=original_cmd[:-1]+['qjoule.F']
        subprocess.run(diagnostic_cmd,cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,
                       timeout=180,check=True)
        link=shlex.split(manifest['commands'][-1])
        subprocess.run(link,cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,timeout=180,check=True)
    test=LOCAL/'finite_probe.f90'
    test.write_text('''program check
  use, intrinsic :: ieee_arithmetic
  implicit none
  real :: d(3), c, x
  d=(/3.,4.,0./)
  c=.5
  x=c*(d(1)**2+d(2)**2+d(3)**2)
  if (.not.ieee_is_finite(x).or.x.ne.12.5) stop 1
  d(2)=ieee_value(0.,ieee_quiet_nan)
  x=c*(d(1)**2+d(2)**2+d(3)**2)
  if (ieee_is_finite(x)) stop 2
end program check
''')
    subprocess.run([fc,'-O2','-fdefault-real-8',str(test),'-o',str(LOCAL/'finite_probe')],
                   cwd=LOCAL,check=True)
    subprocess.run([str(LOCAL/'finite_probe')],cwd=LOCAL,check=True)
    require(sha(obj)==original_sha and sha(ELF)==prior.prior.old.ELF_SHA and
            all(sha(BUILD/(n+'.o'))==h for n,h in reference_counts.items()),
            'Production and V72 diagnostic object integrity')
    save(OUT/'build_manifest.json',dict(base=BASE,production_SHA256=sha(ELF),debug_SHA256=sha(BUILD/'tiegcm2.0'),
          debug_qjoule_object_SHA256=sha(BUILD/'qjoule.o'),V72_retained_objects_SHA256=reference_counts,
          V72_publication_SHA256=sha(V72/'publication_SHA256.json'),
          diff_SHA256=sha(OUT/'diagnostic_source.diff'),
          source_identity_SHA256=sha(OUT/'source_identity.json'),commands=[original_cmd,diagnostic_cmd,link],
          compiler=manifest['compiler'],MPI=manifest['MPI'],finite_nonfinite_test='PASS',
          diagnostic_scope=dict(rank=2,i=34,j=31,k=[26,27,28],steps=[20540,20541])))


def run():
    manifest=load(OUT/'build_manifest.json')
    require(manifest['finite_nonfinite_test']=='PASS' and load(OUT/'source_identity.json')['exact_object_identity'],
            'Reproducible production object and completed preflight')
    require(load(V72/'execution_claim.json')['input_SHA256']==
            load(prior.V71/'execution_claim.json')['input_SHA256'],'V72 input lineage')
    # The V71 supervisor uses the common one-launch budget and rechecks all original input bytes.
    prior.prior.OUT,prior.prior.LOCAL,prior.prior.BUILD=OUT,LOCAL,BUILD
    expected=load(V72/'execution_claim.json')['input_SHA256']
    require(all(sha(prior.prior.old.OLD/n)==h for n,h in expected.items()),'Exact runtime input bytes')
    prior.prior.run()


if __name__=='__main__':
    {'build':build,'run':run}[sys.argv[1]]()
