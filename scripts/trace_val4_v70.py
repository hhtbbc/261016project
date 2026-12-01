"""One-shot diagnostic instrumentation for geographic and magnetic height."""
import sys
import debug_val4_v69 as previous

OUT = previous.ROOT / 'experiments/thermosphere_val4_zpot_mag_trace_v70'
instrument_previous = previous.instrument


def instrument(source):
    source = instrument_previous(source)
    start = source.index('      subroutine dynamo_inputs(')
    end = source.index('      end subroutine dynamo_inputs', start)
    body = source[start:end]
    anchor = '      use params_module,only: dlev,zpbot_dyn,zibot'
    body = body.replace(anchor, '      use, intrinsic :: ieee_arithmetic, only: ieee_is_finite\n' + anchor)

    def guard(stage, field, bounds, indices, neighbors):
        return f"""
      if (.not.all(ieee_is_finite({field}))) then
        do {bounds[0]}
          do {bounds[1]}
            do {bounds[2]}
              if (.not.ieee_is_finite({field}({indices}))) then
                write(6,*) 'V70_{stage}',mytid,istep,iyear,iday,
     |            secs,i,j,k,{field}({indices}),
     |            {neighbors}
                flush(6)
                stop 71
              endif
            enddo
          enddo
        enddo
      endif
"""

    geo = lambda stage, var, low, high: guard(stage,var,
        ('j=lat0,lat1','i=lon0,lon1',f'k={low},{high}'),
        'k,i,j',f'{var}(max({low},k-1),i,j),\n     |            {var}(min({high},k+1),i,j),\n     |            lon0,lon1,lat0,lat1')
    mag = lambda stage, var: guard(stage,var,('k=mlev0,mlev1','j=mlat0,mlat1','i=mlon0,mlon1'),
        'i,j,k',f'{var}(i,j,max(mlev0,k-1)),\n     |            {var}(i,j,min(mlev1,k+1)),mlon0,mlon1,mlat0,mlat1')
    anchor = '! First, transfer lev0:lev1'
    body = body.replace(anchor, geo('GEO_INPUT','zpot','lev0','lev1')+anchor)
    anchor = '      call esmf_set3d_geo(esmf_3dfields,fnames,'
    body = body.replace(anchor, geo('BEFORE_GEO_PACK','zpotdyn','mlev0','mlev1')+anchor)
    anchor = "      call esmf_regrid(geo_zpot ,mag_zpot, 'geo2mag',3)"
    body = body.replace(anchor,
        '      call esmf_get_3dfield(geo_zpot,diag_geo,"ZPOT")\n'
        '      if (.not.all(ieee_is_finite(diag_geo))) then\n'
        "        write(6,*) 'V70_GEO_PACK',mytid,istep,iyear,iday,secs\n"
        '        flush(6)\n        stop 71\n      endif\n'+anchor+'\n'
        '      call esmf_get_3dfield(mag_zpot,zpot_mag,"ZPOT")\n'
        +mag('AFTER_ESMF_SMM','zpot_mag'))
    anchor = '      integer :: i,j,k'
    body = body.replace(anchor, '      real,pointer :: diag_geo(:,:,:)\n'+anchor,1)
    anchor = '      use params_module,only: dlev,zpbot_dyn,zibot'
    body = body.replace(anchor,'      use init_module,only: iyear,iday,secs\n'+anchor)
    body = body.replace('      call esmf_get_3dfield(mag_zpot  ,zpot_mag,  "ZPOT    ")',
        '      call esmf_get_3dfield(mag_zpot  ,zpot_mag,  "ZPOT    ")\n'+mag('MAG_POINTER','zpot_mag'))
    previous.require(body.count('V70_') == 5,'All trace stages inserted')
    return source[:start]+body+source[end:]


if __name__ == '__main__':
    previous.OUT = OUT
    previous.LOCAL = OUT / 'data_local'
    previous.BUILD = previous.LOCAL / 'build'
    previous.instrument = instrument
    {'build': previous.build, 'run': previous.run}[sys.argv[1]]()
