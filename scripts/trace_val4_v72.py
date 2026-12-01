"""Build and run the single V72 VAL4 diagnostic cold start."""
import difflib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

import trace_val4_v71 as prior

ROOT, SRC, ELF = prior.ROOT, prior.SRC, prior.ELF
sha, require, save, load = prior.sha, prior.require, prior.save, prior.load
V71=prior.OUT
BASE='804e1512a40361b620231a6673e0c55e3ff418be'
OUT=ROOT/'experiments/thermosphere_val4_input_first_nan_v72'
LOCAL=OUT/'data_local'
BUILD=LOCAL/'build'
WINDOW=20540

STATE='''
      subroutine v72_state(stage,p,c,check,mask)
      use fields_module,only: tn,o1,o2,he,tn_nm,o1_nm,o2_nm,he_nm
      use mpi_module,only: mytid,lon0,lon1,lat0,lat1
      use init_module,only: istep,iyear,iday,secs
      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
      implicit none
      character(*),intent(in) :: stage
      integer,intent(in) :: p,c,check,mask
      integer :: i,j,k,s,v
      real :: a(4),an(4),n2d
      logical :: tracked,owned,scan
      if (istep.lt.20540.or.istep.gt.20542) return
      write(6,*) 'V72_STAGE ',stage,mytid,istep,iyear,iday,secs,
     |  p,c,check,mask,lon0,lon1,lat0,lat1
      do s=1,2
        do j=max(lat0-2,29),min(lat1+2,33)
          do i=max(lon0-2,1),min(lon1+2,76)
            owned=i.ge.lon0.and.i.le.lon1.and.
     |            j.ge.lat0.and.j.le.lat1
            tracked=j.eq.31.and.(i.eq.1.or.i.eq.39.or.i.eq.73)
            scan=check.eq.s.and.owned.and.
     |            (i.ge.3.and.i.le.74.or.mask.eq.7)
            if (.not.(scan.or.tracked)) cycle
            do k=1,ubound(tn,1)
              a=(/tn(k,i,j,s),o1(k,i,j,s),o2(k,i,j,s),he(k,i,j,s)/)
              an=(/tn_nm(k,i,j,s),o1_nm(k,i,j,s),o2_nm(k,i,j,s),
     |             he_nm(k,i,j,s)/)
              n2d=1.-a(3)-a(2)-a(4)
              if (tracked.or.(scan.and.any(.not.ieee_is_finite(a))))
     |          write(6,*) 'V72_STATE ',stage,mytid,istep,i,j,k,s,
     |            owned,a,n2d,an,ieee_is_finite(a)
              if (.not.scan) cycle
              do v=1,4
                if (v.eq.1.and.mask.eq.2) cycle
                if (v.gt.1.and.mask.eq.1) cycle
                if (.not.ieee_is_finite(a(v))) then
                  write(6,*) 'V72_STOP_STATE ',stage,mytid,
     |              istep,iyear,iday,secs,i,j,k,s,v,a
                  flush(6)
                  stop 72
                endif
              enddo
            enddo
          enddo
        enddo
      enddo
      flush(6)
      end subroutine v72_state

      subroutine v72_aux(stage,i,j,k,value,vals)
      use fields_module,only: itp,itc
      use mpi_module,only: mytid
      use init_module,only: istep,iyear,iday,secs
      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite
      implicit none
      character(*),intent(in) :: stage
      integer,intent(in) :: i,j,k
      real,intent(in) :: value,vals(8)
      if (istep.lt.20540.or.istep.gt.20542) return
      if (i.lt.3.or.i.gt.74.or.j.lt.29.or.j.gt.33) return
      if (j.eq.31.and.(i.eq.39.or.i.eq.73)) then
        write(6,*) 'V72_AUX ',stage,mytid,istep,i,j,k,itp,itc,
     |    value,vals
      endif
      if (.not.ieee_is_finite(value)) then
        write(6,*) 'V72_STOP_AUX ',stage,mytid,istep,iyear,iday,
     |    secs,i,j,k,itp,itc,value,vals
        flush(6)
        stop 72
      endif
      end subroutine v72_aux
'''


def insert(source,anchor,lines,before=False,last=False):
    require(anchor in source, 'Missing source anchor '+anchor)
    i=(source.rindex(anchor) if last else source.index(anchor))
    if not before:
        i+=len(anchor)
    return source[:i]+lines+source[i:]


def probe(stage, check='itp', mask=7):
    return f"\n      call v72_state('{stage}',itp,itc,{check},{mask})\n"


def advancement(s):
    for anchor,stage,check,mask,before,last in (
        ('      call tuvz_lbc(istep,iyear,iday,secs,itp)','PRE_LBC','itp',7,True,False),
        ('      call tuvz_lbc(istep,iyear,iday,secs,itp)','POST_LBC','itp',7,False,False),
        ('      call addiag(','PRE_ADDIAG','itp',7,True,False),
        ('      if (debug) write(6,"(\'advance after addiag\')")','POST_ADDIAG','itp',7,False,False),
        ('        call mp_polelats(itp)','POST_POLE','itp',7,False,False),
        ('        call mp_bndlats(f4d,nf4d,itp)','POST_LAT','itp',7,False,False),
        ('        call mp_bndlons(f4d,nf4d,itp)','POST_LON','itp',7,False,False),
        ('      call dynamics(nstep,istep)','PRE_DYNAMICS','itp',7,True,False),
        ('      call dynamics(nstep,istep)','POST_DYNAMICS','itc',3,False,False),
        ('      call mp_periodic_f4d(itc)','PRE_PERIODIC','itc',3,True,False),
        ('      call mp_periodic_f4d(itc)','POST_PERIODIC','itc',7,False,False),
        ('      itmp = itp\n      itp = itc\n      itc = itmp','PRE_ROTATION','itc',7,True,True),
        ('      itmp = itp\n      itp = itc\n      itc = itmp','POST_ROTATION','itp',7,False,True)):
        s=insert(s,anchor,probe(stage,check,mask),before,last)
    return s


def dynamics(s):
    for anchor,stage,check,mask,before in (
        ("      call timer(time0,time1,'DT',0,0)",'PRE_DT','itp',7,True),
        ("      call timer(time0,time1,'DT',1,0)",'POST_DT','itc',1,False),
        ("      call timer(time0,time1,'DUV',1,0)",'POST_DUV','itc',1,False),
        ("      call timer(time0,time1,'CMPMAJOR',0,0)",'PRE_COMP','itp',7,True),
        ("      call timer(time0,time1,'CMPMAJOR',1,0)",'POST_COMP','itc',3,False)):
        line=next(line for line in s.splitlines() if line.startswith(anchor))
        s=insert(s,line,probe(stage,check,mask),before)
    return s


def thermal(s):
    s=insert(s,'      implicit none',
        '      use fields_module,only: itp,itc\n',before=True)
    checks={
      '          total_heat(k,i) = total_heat(k,i)+qm(k,i)':(
        'DT_HEAT','total_heat(k,i)',[
          'qm(k,i)','dudz(k,i)','dvdz(k,i)','qji_tn(k,i,lat)',
          'tn(k,i,lat)','mbar(k,i)','km(k,i,lat)','rkm12(k,i,lat)']),
      '          cptn(k,i) = cptn(k,i)-expz(k)*total_heat(k,i) ! s1':(
        'DT_CPTN','cptn(k,i)',[
          'total_heat(k,i)','advec_tn(k,i,lat)','tnsmooth(k,i,lat)',
          'cp(k,i,lat)','expz(k)','dtx2inv','tn(k,i,lat)','mbar(k,i)']),
      '          q(k,i) = q(k,i)-expz(k)*qpart(k,i)':(
        'DT_Q','q(k,i)',[
          'qpart(k,i)','p(k,i)','r(k,i)','rhs(k,i)','mbar(k,i)',
          'w_upd(k,i,lat)','cool_imp(k,i,lat)','cool_exp(k,i,lat)']),
      '        rhs(lev0,i) = rhs(lev0,i)-2.*p(lev0,i)*tnlbc(i,lat)':(
        'DT_LBC_RHS','rhs(lev0,i)',[
          'p(lev0,i)','q(lev0,i)','r(lev0,i)','tnlbc(i,lat)',
          'tn(lev0,i,lat)','cptn(lev0,i)','expz(lev0)','dz'])}
    for anchor,(name,value,operands) in checks.items():
        k='lev0' if name=='DT_LBC_RHS' else 'k'
        lines=f"\n          call v72_aux('{name}',i,lat,{k},{value},\n"
        lines+="     |      (/"+',\n     |        '.join(operands)+"/))\n"
        s=insert(s,anchor,lines)
    s=insert(s,'      call trsolv(p,q,r,rhs',
        '      call v72_tri_switch(.true.)\n',before=True)
    anchor='     |  lev0,lev1-1,lon0,lon1,nlonp4,lat,0)'
    s=insert(s,anchor,'\n      call v72_tri_switch(.false.)\n')
    s=insert(s,anchor,"""
      do i=max(lon0,3),min(lon1,74)
        do k=lev0,lev1-1
          call v72_aux('DT_TRSOLV_RETURN',i,lat,k,tn_upd(k,i,lat),
     |      (/p(k,i),q(k,i),r(k,i),rhs(k,i),tn(k,i,lat),
     |        tnsmooth(k,i,lat),advec_tn(k,i,lat),mbar(k,i)/))
        enddo
      enddo
""")
    s=insert(s,'      call filter_tn(tn_upd,lev0,lev1,lon0,lon1,lat0,lat1,kut)',
        probe('DT_FILTER_RETURN','itc',1))
    return s


def composition(s):
    s=insert(s,'      implicit none',
        '      use fields_module,only: itp,itc\n',before=True)
    s=insert(s,'! Filter the new composition species:',
        probe('COMP_RAW','itc',2),before=True)
    for field,stage in (('o2','COMP_O2_FILTER'),('o1','COMP_O1_FILTER'),('he','COMP_HE_FILTER')):
        anchor=f'call filter_o2o({field}_upd,lev0,lev1,lon0,lon1,lat0,lat1)'
        s=insert(s,anchor,probe(stage,'itc',2))
    return s


def tridiagonal(s):
    s=insert(s,'      integer :: k,kk,i,lonbeg,lonend',"""
      logical :: v72_tri
      common /v72_solver/ v72_tri
""")
    locations=(
        ('          w2(k-1,i) = c(k-1,i) / w1(k-1,i)','TRI_DIV_PIVOT','w2(k-1,i)',
         'c(k-1,i),w1(k-1,i),a(k,i),b(k,i),f(k,i)'),
        ('          w1(k,i) = b(k,i) - w1(k,i)','TRI_SUB_PIVOT','w1(k,i)',
         'a(k,i),b(k,i),w2(k-1,i),w1(k-1,i),f(k,i)'),
        ('          w3(k,i) = w3(k,i) / w1(k,i)','TRI_FORWARD_RHS','w3(k,i)',
         'a(k,i),f(k,i),w3(k-1,i),w1(k,i),b(k,i)'),
        ('          x(k,i) = w3(k,i) - x(k,i)','TRI_BACKSUB','x(k,i)',
         'w3(k,i),w2(k,i),x(k+1,i),w1(k,i),f(k,i)'))
    for anchor,stage,result,operands in locations:
        s=insert(s,anchor,f"""
          if (v72_tri) call v72_aux('{stage}',i,lat,k,
     |      {result},(/{operands},
     |      0.,0.,0./))
""")
    return s+"""
      subroutine v72_tri_switch(enabled)
      implicit none
      logical,intent(in) :: enabled
      logical :: v72_tri
      common /v72_solver/ v72_tri
      v72_tri=enabled
      end subroutine v72_tri_switch

      block data v72_tri_default
      implicit none
      logical :: v72_tri
      common /v72_solver/ v72_tri
      data v72_tri /.false./
      end block data v72_tri_default
"""


def compiled_source(name):
    if name in ('addiag.F','advance.F','pdynamo.F'):
        p=V71/'data_local/build'/name
    else:
        p=SRC/name
    require(p.resolve()==p and p.is_file(),'Source '+name)
    return p


def build():
    require(OUT.resolve()==OUT and not OUT.exists(),'Fresh work scope')
    require(sha(ELF)==prior.old.ELF_SHA,'Production ELF')
    names=('addiag.F','advance.F','pdynamo.F','dynamics.F','dt.F','comp.F','trsolv.F')
    freeze=('advance.F','dynamics.F','fields.F','mpi.F','advec.F','comp.F',
            'comp_o2o.F','hdif.F','smooth.F','dt.F','trsolv.F','lbc.F','filter.F',
            'addiag.F','pdynamo.F')
    previous=load(V71/'build_manifest.json')
    require(sha(V71/'diagnostic_source.diff')==previous['diff_SHA256'],'V71 diff')
    require(sha(V71/'data_local/build/tiegcm2.0')==previous['debug_SHA256'],'V71 debug executable')
    for n,identity in previous['sources'].items():
        require(sha(SRC/n)==identity['SHA256'] and sha(ELF.parent/(Path(n).stem+'.o'))==
                identity['object_SHA256'],'V71 production source/object identity')
    tracked={}
    for p in (V71/'publication_SHA256.json',ROOT/'scripts/trace_val4_v71.py',
              ROOT/'scripts/analyze_val4_v71.py'):
        require(p.read_bytes()==subprocess.check_output(['git','show',f'{BASE}:{p.relative_to(ROOT)}']),
                'V71 published identity '+p.name)
        tracked[str(p.relative_to(ROOT))]=sha(p)
    for name,h in load(V71/'publication_SHA256.json').items():
        require(sha(ROOT/name)==h,'Frozen V71 artifact '+name)
        tracked[name]=h
    listed=(ELF.parent/'Srcfiles').read_text().splitlines()
    require(all(n in listed for n in freeze),'Actual production Srcfiles')
    field=(SRC/'fields.F').read_text()
    mpi=(SRC/'mpi.F').read_text()
    for name in ('tn','o1','o2','he'):
        require(f'%data => {name}\n' in field,'f4d target '+name)
    require('nf4d_hist     = 28' in field and 'do n=1,nf4d_hist' in mpi and
            'call mp_periodic_f4d(itc)' in (SRC/'advance.F').read_text(),'Periodic contract')
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    for p in ELF.parent.iterdir():
        if p.suffix in ('.o','.mod') or p.name in ('Makefile','Make.env','Make.workspace','Srcfiles','defs.h'):
            require(p.resolve()==p and p.is_file(),'Source build asset')
            shutil.copy2(p,BUILD/p.name)
    # Reconstruct the V71 additions from pinned production rather than trusting a modified copy.
    prior_text={'addiag.F':prior.addiag((SRC/'addiag.F').read_text())+prior.STAGE,
          'advance.F':prior.advance((SRC/'advance.F').read_text()),
          'pdynamo.F':prior.magnetic((SRC/'pdynamo.F').read_text())}
    for n,s in prior_text.items():
        require(compiled_source(n).read_bytes()==s.encode(),'Exact V71 guard reproduction '+n)
    originals={n:compiled_source(n).read_text() for n in names}
    new=originals|{'advance.F':advancement(originals['advance.F']),
        'addiag.F':originals['addiag.F']+STATE,
        'dynamics.F':dynamics(originals['dynamics.F']),
        'dt.F':thermal(originals['dt.F']),'comp.F':composition(originals['comp.F']),
        'trsolv.F':tridiagonal(originals['trsolv.F'])}
    patch=''
    for n in names:
        stream=iter(new[n].splitlines())
        require(all(any(x==line for x in stream) for line in originals[n].splitlines()),'Original statements intact')
        delta=list(difflib.unified_diff(originals[n].splitlines(True),new[n].splitlines(True),
                                      fromfile='reference/'+n,tofile='diagnostic/'+n))
        require(all(len(line.rstrip('\n'))<=73 for line in delta if line.startswith('+')
                    and not line.startswith('+++')),'Fixed columns '+n)
        patch+=''.join(delta)
        (BUILD/n).write_text(new[n])
    (OUT/'diagnostic_source.diff').write_text(patch)
    targets=[Path(n).stem+'.o' for n in names]+['tiegcm2.0']
    planned=subprocess.check_output(['make','-n',*targets],cwd=BUILD,text=True)
    fc=str(ROOT/'.envs/tiegcm/bin/mpifort')
    commands=[l for l in planned.splitlines() if l.startswith(fc+' ')]
    require(len(commands)==len(names)+1 and
            all('-O2' in c and '-fdefault-real-8' in c for c in commands[:-1]),'Original compiler flags')
    with (LOCAL/'compiler.log').open('x') as log:
        for command in commands:
            subprocess.run(shlex.split(command),cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,
                           timeout=180,check=True)
    check=subprocess.check_output(['nm',str(BUILD/'tiegcm2.0')],text=True)
    require(all(x in check for x in ('v72_state_','v72_aux_','v71_zstage_')),'Link probe symbols')
    test=LOCAL/'finite_probe.f90'
    test.write_text('''program check
  use, intrinsic :: ieee_arithmetic
  implicit none
  real :: value, a(4)
  value=ieee_value(0.,ieee_quiet_nan)
  a=[100.,0.2,0.1,1.e-6]
  if (.not.all(ieee_is_finite(a))) stop 1
  a(3)=value
  if (ieee_is_finite(a(3)).or.ieee_is_finite(1.-a(2)-a(3)-a(4))) stop 2
end program check
''')
    subprocess.run([fc,'-O2','-fdefault-real-8',str(test),'-o',str(LOCAL/'finite_probe')],
                   cwd=LOCAL,check=True)
    subprocess.run([str(LOCAL/'finite_probe')],cwd=LOCAL,check=True)
    save(OUT/'build_manifest.json',dict(baseline=BASE,V71_SHA256=tracked,
        sources={n:sha(SRC/n) for n in freeze},original_objects={n:sha(ELF.parent/(Path(n).stem+'.o')) for n in freeze},
        build_inputs_SHA256={n:sha(ELF.parent/n) for n in ('Makefile','Make.env','Make.workspace','Srcfiles')},
        commands=commands,production_SHA256=sha(ELF),debug_SHA256=sha(BUILD/'tiegcm2.0'),
        diff_SHA256=sha(OUT/'diagnostic_source.diff'),synthetic_finite_nonfinite_test='PASS',
        compiler=subprocess.check_output([fc,'--version'],text=True).splitlines()[0],
        MPI=subprocess.check_output([str(ROOT/'.envs/tiegcm/bin/mpirun'),'--version'],text=True).splitlines()[0],
        source_windows={'advance':list(range(20540,20543)),'V71_retained':20519}))


def run():
    prior.OUT,prior.LOCAL,prior.BUILD=OUT,LOCAL,BUILD
    expected={'seed.nc':'a710e39b9b992cab55b839e1ab11298305e02d0205135efa5a93254cb30fd4e7',
              'gpi.nc':'6dcdfa44fa8f2349e33a484aca27d59e147662a900214ae32772d7ee20fa0567',
              'input.inp':'959424a63d5d8fd7b5a4182845440f10d1aa706e312a8b7f3c613bb04103534f'}
    require(load(V71/'execution_claim.json')['input_SHA256']==expected and
            all(sha(prior.old.OLD/n)==h for n,h in expected.items()),'Exact V71 inputs')
    require(load(OUT/'build_manifest.json')['synthetic_finite_nonfinite_test']=='PASS','Preflight')
    prior.run()


if __name__=='__main__':
    {'build':build,'run':run}[sys.argv[1]]()
