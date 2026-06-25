from astropy.io import fits
from astropy.table import Table

with fits.open('fits_data/20230610/srh_0306_20230610T000222.fit') as f:
    for i, hdu in enumerate(f):
        if hasattr(hdu, 'data') and hdu.data is not None and hasattr(hdu, 'columns'):
            t = Table(hdu.data)
            for col in list(t.columns):
                if t[col].dtype.kind == 'c':
                    del t[col]
            t.write(f'srh_debug_hdu{i}.csv', format='ecsv', overwrite=True)
            print(f'HDU {i} ({hdu.name}): записан в srh_debug_hdu{i}.csv')
        else:
            print(f'HDU {i} ({hdu.name}): пропущен (нет табличных данных)')
