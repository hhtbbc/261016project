"""Build an insertion-only ionization trace and replay VAL4 once."""
import difflib
import os
import shlex
import shutil
import subprocess
import sys
from uuid import uuid4

import trace_val4_v75 as v75

ROOT, SRC, ELF = v75.ROOT, v75.SRC, v75.ELF
sha, require, save, load = v75.sha, v75.require, v75.save, v75.load
v71, INPUTS = v75.v71, v75.INPUTS
OUT = ROOT / 'experiments/thermosphere_val4_ion_production_first_negative_v76'
LOCAL = OUT / 'data_local'
BUILD = LOCAL / 'build'
BASE = '8e40eaf87dd0d1e678668c080b85d4361b20ad51'
IDENTITIES = {
    'aurora': ('c942e4c78624b511da83290f236ac84b727aac98e4b6398f55d68673106f9cc8',
               'e0b52fb816104514d0386334b63478ef01906194e733591779a8d63fb963c454'),
    'qrj': ('d8b5204b223fa16ae29da7538194bb71120556cf26e021db6fb4774dd811c8ae',
            '0ea874c67de1377322056092f2ec031f419c5f97eb56a77e35eeae629cba69c7'),
    'qinite': ('30ca9a0ad231410ff083fe1dbc38e0814934082c8fa741c1cc32a83f6f96c182',
               '28c8a991559a738f817cf0baaf6870ddf5a575e3994e4e70154e313878648f4f'),
}
V75_ELF = '1b83d03dc51a71e46d86686ca2648be874491b94bf5d13810485780bb037150b'
V75_ELDEN = 'a93c38ab80d3055b4d0ca134f2469b11e34217da10ba22808be4610b6e9b2adb'
USES = '''      use,intrinsic :: ieee_arithmetic,only: ieee_is_finite
      use init_module,only: iyear,iday,secs
      use mpi_module,only: mytid
      use fields_module,only: itp,itc
'''
GATE = '''      trace76=(mytid.eq.2.and.lat.eq.31.and.lev1.eq.29.and.
     |  lon0.le.34.and.lon1.ge.34.and.istep.le.20541)
'''
DECL = '''      logical :: trace76
      integer :: k76
      real :: vals76(23)
'''
RATES = 'qnp({k},{i},lat);qo2p({k},{i},lat);qn2p({k},{i},lat)'


def probe(tag, values, k='k', i='i', condition=None):
    expressions = values.format(k=k, i=i).split(';')
    n = len(expressions)
    data = ',\n     |       '.join(expressions)
    test = condition or 'trace76.and.i.eq.34.and.k.ge.28'
    return f"""          if ({test}) then
            vals76(1:{n})=(/
     |       {data} /)
            write(6,*) 'V76 {tag}',istep,mytid,34,lat,{k},
     |        itp,itc,iyear,iday,secs,vals76(1:{n})
            if (.not.all(ieee_is_finite(vals76(1:{n})))) then
              write(6,*) 'V76 STOP {tag}',istep,mytid,
     |          34,lat,{k}
              flush(6)
              stop 76
            endif
          endif
"""


def loop_probe(tag, values):
    return ('''      if (trace76) then
        do k76=28,29
'''+probe(tag,values,k='k76',i='34',condition='trace76')+'''        enddo
      endif
''')


def instrument(name, source):
    start,end = {
        'qrj': ('      subroutine qrj(', '      end subroutine qrj'),
        'qinite': ('      subroutine qinite(', '      end subroutine qinite'),
        'aurora': ('      subroutine aurora_ions (', '      end subroutine aurora_ions'),
    }[name]
    left = source.index(start)
    right = source.index(end,left)
    section = source[left:right]

    def insert(anchor, lines):
        nonlocal section
        require(section.count(anchor)==1, f'{name}: unique anchor {anchor}')
        section=section.replace(anchor,lines+anchor,1)

    if name == 'qrj':
        insert('      use input_module,only: f107,f107a',USES+'      use init_module,only: istep\n')
        insert('      integer :: k,i,l,ier',DECL+'      real :: old76(3)\n')
        insert('      if (debug) write(6,',GATE+loop_probe('QRJ_INPUT',
            'sco2({k},{i});sco1({k},{i});scn2({k},{i});'
            'tn({k},{i});o2({k},{i});o1({k},{i});n2({k},{i});'
            'n4s({k},{i});xnmbari({k},{i});f107;f107a'))
        insert('      qnop  (lev0:lev1',loop_probe('QRJ_ZERO',RATES))
        insert('            qnp(k,i,lat) = qnp(k,i,lat)+sigin4s(l)*sum1(k,i)',
               '''            if (trace76.and.i.eq.34.and.k.ge.28) then
              old76=(/qnp(k,i,lat),qo2p(k,i,lat),qn2p(k,i,lat)/)
            endif
''')
        insert('            qop2p(k,i,lat) = qop2p(k,i,lat)+absorp_o*brop2pPh(l)',
               probe('QRJ_BAND_CROSS',RATES+';old76(1);old76(2);old76(3);'
                     'real(l);sigin4s(l);sum1(k,i);ioniz_o2;ioniz_n2;'
                     'BElectronI(1,l);BElectronI(3,l)',
                     condition='''trace76.and.i.eq.34.and.k.ge.28.and.
     |        (any(old76.ge.0..and.
     |         (/qnp(k,i,lat),qo2p(k,i,lat),qn2p(k,i,lat)/).lt.0.)
     |         .or..not.all(ieee_is_finite(
     |         (/qnp(k,i,lat),qo2p(k,i,lat),qn2p(k,i,lat)/))))'''))
        insert('           mn_o2(k,i)=mn_o2(k,i)*xnmbari(k,i)',
               probe('QRJ_CONVERT_INPUT',RATES+';mn_n(k,i);mn_o2(k,i);mn_n2(k,i);'
                     'xnmbari(k,i);di_o2(k,i);di_n2(k,i)'))
        insert('           qo2p(k,i,lat) = qo2p(k,i,lat)*mn_o2(k,i)-di_o2(k,i)',
               probe('QRJ_CONVERT',RATES+';mn_n(k,i);mn_o2(k,i);mn_n2(k,i);di_o2(k,i);di_n2(k,i)'))
        insert('           qop(k,i,lat) = qop(k,i,lat)*mn_o1(k,i)+0.54*di_o2(k,i)',
               probe('QRJ_OUT',RATES))
    elif name == 'qinite':
        insert('      implicit none',USES+'      use init_module,only: istep\n')
        insert('      integer :: i,k,l,nlevs,ier',DECL)
        insert('      sa(:,1) =',GATE+loop_probe('QIN_IN',RATES+
            ';o2({k},{i});o1({k},{i});n2({k},{i});xnmbari({k},{i});'
            'vo2({k},{i});vo1({k},{i});vn2({k},{i})'))
        insert('          qo2p(k,i,lat) = qo2p(k,i,lat)+0.67*qbo2(k,i)*xnmbari(k,i)',
               probe('QIN_ADD',RATES+';qbo2(k,i);qbn2(k,i);xnmbari(k,i);'
                     'o2i(k,i);n2i(k,i);0.14*qbn2(k,i)*xnmbari(k,i);'
                     '0.67*qbo2(k,i)*xnmbari(k,i);0.86*qbn2(k,i)*xnmbari(k,i)'))
        insert('          qtef(k,i,lat) = qtef(k,i,lat)+',
               probe('QIN_OUT',RATES))
    else:
        insert('      implicit none',USES)
        insert('      integer :: i,k,nlevs',DECL)
        insert('      qia(:) =',GATE+loop_probe('AUR_IN',RATES+
            ';tn({k},{i});o2({k},{i});o1({k},{i});n2({k},{i});'
            'barm({k},{i});alfa1({i});alfa2({i});alfa3({i});'
            'eflux1({i});eflux2({i});eflux3({i});cusp({i});drizl({i})'))
        insert('      call addfld(\'QAURORA\'', '''      if (trace76) then
        do k76=27,28
'''+probe('AUR_LOCAL','qo2p_aur({k},{i});qn2p_aur({k},{i});'
                  'qsum({k},{i});denom({k},{i});o2({k},{i});n2({k},{i});'
                  'o1({k},{i});qia(2);qia(1);rmass_o2;rmass_n2',
                  k='k76',i='34',condition='trace76')+'''        enddo
      endif
''')
        insert('          qo2p(k,i,lat) = qo2p(k,i,lat)+sqrt',
               probe('AUR_INNER_IN',RATES+';qo2p_aur(k,i);qo2p_aur(k-1,i);qn2p_aur(k,i);qn2p_aur(k-1,i)'))
        insert('          qtef(k,i,lat) = qtef(k,i,lat)+1.57*sqrt',
               probe('AUR_INNER_OUT',RATES))
        insert('        qo2p(lev1,i,lat)= qo2p(lev1,i,lat)+',
               probe('AUR_TOP',RATES+
                   ';qo2p_aur(lev1-1,i);qo2p_aur(lev1-2,i);'
                   'qn2p_aur(lev1-1,i);qn2p_aur(lev1-2,i);'
                   '1.5*qo2p_aur(lev1-1,i);0.5*qo2p_aur(lev1-2,i);'
                   '1.5*qn2p_aur(lev1-1,i);0.5*qn2p_aur(lev1-2,i);'
                   '1.5*qo2p_aur(lev1-1,i)-0.5*qo2p_aur(lev1-2,i);'
                   '1.5*qn2p_aur(lev1-1,i)-0.5*qn2p_aur(lev1-2,i);'
                   '.22/.7*(1.5*qn2p_aur(lev1-1,i)-0.5*qn2p_aur(lev1-2,i))',
                   k='lev1',condition='trace76.and.i.eq.34'))
        insert('        qtef(lev1,i,lat) = qtef(lev1,i,lat)+1.57*',
               probe('AUR_TOP_OUT',RATES,k='lev1',condition='trace76.and.i.eq.34')+
               '''          if (trace76.and.i.eq.34) flush(6)
''')
    return source[:left]+section+source[right:]


def inputs():
    v75.inputs()
    for name,(source,obj) in IDENTITIES.items():
        require(sha(SRC/f'{name}.F')==source and sha(ELF.parent/f'{name}.o')==obj,
                f'{name} production bytes')


def build():
    require(OUT==OUT.resolve() and not OUT.exists(),'Fresh project build')
    inputs()
    pending=subprocess.check_output(['git','rev-parse','HEAD','origin/main'],cwd=ROOT,text=True)
    require(pending.split()==[BASE,BASE],'V75 local baseline')
    for line in (v75.OUT/'artifact_sha256.txt').read_text().splitlines():
        digest,path=line.split(maxsplit=1)
        require(sha(ROOT/path)==digest,f'Historical artifact {path}')
    external={r['path']:r['sha256'] for r in load(ROOT/'configs/external-assets.json')['assets'] if 'sha256' in r}
    for name,(source,_) in IDENTITIES.items():
        require(external[f'third_party/TIEGCM2.0/src/{name}.F']==source,'External manifest identity')
    parent=load(v75.OUT/'build_manifest.json')
    require(sha(v75.BUILD/'tiegcm2.0')==V75_ELF==parent['debug_SHA256'],'V75 DEBUG ELF')
    require(sha(v75.BUILD/'elden.o')==V75_ELDEN==parent['debug_elden_SHA256'],'Retained elden guard')
    plans,patches,diffs={},{},[]
    for name in IDENTITIES:
        source=SRC/f'{name}.F'
        require(f'{name}.F' in (ELF.parent/'Srcfiles').read_text().splitlines(),'Link member')
        plan=subprocess.check_output(['make','-Bn',f'{name}.o'],cwd=ELF.parent,text=True)
        cmd=next(shlex.split(line) for line in reversed(plan.splitlines())
                 if line.endswith(str(source)) and ' -c ' in line)
        require('-O2' in cmd and '-fdefault-real-8' in cmd,'Frozen flags')
        plans[name]=cmd
        raw=source.read_text()
        new=instrument(name,raw)
        patch=list(difflib.unified_diff(raw.splitlines(True),new.splitlines(True),
                            f'production/{name}.F',f'diagnostic/{name}.F'))
        long=[x for x in patch if x.startswith('+ ') and len(x.rstrip('\n'))>73]
        require(not long and not any(x.startswith('- ') for x in patch),
                f'{name} insertion-only, fixed format violations {long}')
        patches[name]=new
        diffs.extend(patch)
    OUT.mkdir()
    LOCAL.mkdir(mode=0o700)
    BUILD.mkdir()
    objects={}
    for p in v75.BUILD.iterdir():
        if p.suffix in ('.o','.mod'):
            require(p.resolve()==p and p.is_file(),'Pinned parent path')
            shutil.copy2(p,BUILD/p.name)
            if p.suffix=='.o':
                objects[p.name]=sha(p)
    (OUT/'diagnostic_source.diff').write_text(''.join(diffs))
    commands=[]
    with (LOCAL/'compiler.log').open('x') as log:
        for name,cmd in plans.items():
            subprocess.run(cmd,cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
            require(sha(BUILD/f'{name}.o')==IDENTITIES[name][1]==objects[f'{name}.o'],
                    f'{name} production byte-identical rebuild')
            (BUILD/f'{name}.F').write_text(patches[name])
            diag=cmd[:-1]+[f'{name}.F']
            subprocess.run(diag,cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
            commands.extend([cmd,diag])
        link=parent['commands'][-1]
        subprocess.run(link,cwd=BUILD,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=180)
        commands.append(link)
    test=LOCAL/'finite_probe.f90'
    test.write_text('''program check
use,intrinsic :: ieee_arithmetic
implicit none
real :: x(4), q
x=[1.,4.,ieee_value(0.,ieee_quiet_nan),ieee_value(0.,ieee_positive_inf)]
q=1.5*x(1)-0.5*x(2)
if (.not.ieee_is_finite(q).or.q.ne.-0.5) stop 1
if (any(ieee_is_finite(x(3:4)))) stop 2
end program
''')
    subprocess.run([commands[0][0],'-O2','-fdefault-real-8',test,'-o','finite_probe'],
                   cwd=LOCAL,check=True)
    subprocess.run([LOCAL/'finite_probe'],cwd=LOCAL,check=True)
    require(all(sha(BUILD/name)==digest for name,digest in objects.items()
                if name.removesuffix('.o') not in IDENTITIES),'All other objects intact')
    inputs()
    save(OUT/'source_identity.json',{name:dict(source_SHA256=source,production_object_SHA256=obj,
          rebuilt_object_SHA256=obj,debug_object_SHA256=sha(BUILD/f'{name}.o'))
          for name,(source,obj) in IDENTITIES.items()})
    save(OUT/'build_manifest.json',dict(base=BASE,production_SHA256=sha(ELF),
          debug_SHA256=sha(BUILD/'tiegcm2.0'),V75_ELF_SHA256=V75_ELF,
          retained_elden_SHA256=sha(BUILD/'elden.o'),V75_objects=objects,
          compiler=parent['compiler'],MPI=parent['MPI'],commands=commands,
          diff_SHA256=sha(OUT/'diagnostic_source.diff'),finite_nonfinite_test='PASS'))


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
    require(load(v75.OUT / 'execution_claim.json')['input_SHA256'] == INPUTS, 'V75 lineage')
    with old.execution_lock(old.env.PACKAGE / 'autumn_execution_lock_local'):
        require(not work.exists() and not claim.exists(), 'Only one cold start')
        resources = v71.available(p)
        run_id = uuid4().hex
        save(claim, dict(run_id=run_id, resources=resources, role='DEBUG_ONLY',
                         source_run='62323dda8bc049c7a5a57d7cba2beec2',
                         launch_limit=1, input_SHA256=INPUTS, UTC=v71.now()))
        work.mkdir(mode=0o700)
        argv = v71.model_argv(p, run_id)
        print('V76 DEBUG_ONLY START', run_id, flush=True)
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
