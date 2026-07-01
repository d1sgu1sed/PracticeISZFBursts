set terminal pngcairo size 2700,1500 enhanced font 'arial, 30' lw 2

set palette defined (0  0.0 0.0 0.5, 1  0.0 0.0 1.0, 2  0.0 0.5 1.0, 3  0.0 1.0 1.0,\
     4  0.5 1.0 0.5, 5  1.0 1.0 0.0, 6  1.0 0.5 0.0, 7  1.0 0.0 0.0, 8  0.5 0.0 0.0)

output_dir=ARG1
date=ARG2
YEAR=date[1:4]

# Время начала и конца измерений (формат HHMMSS)
fits_time_start = ARG3
fits_time_end = ARG4
min_time = (ARG3[1:2] + 0) * 3600 + (ARG3[3:4] + 0) * 60 + (ARG3[5:6] + 0)
max_time = (ARG4[1:2] + 0) * 3600 + (ARG4[3:4] + 0) * 60 + (ARG4[5:6] + 0)

outfile = sprintf("%s/SP_%s.png", output_dir, date)
print(outfile)
set output outfile
set key noautotitle

set multiplot layout 1,1\
    margins 0.1,0.85,0.12,0.95\
    spacing 0.1,0.15

set datafile separator " "
set xdata time
set timefmt "%s"
set format x "%H:%M:%S"
set xrange [min_time:max_time]
set view map

# fits_cmd = sprintf("python3 download_fits.py --source sp --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
# print fits_cmd
# system(fits_cmd)

set ytics (100, 200, 300, 400, 500, 1000)
set cbrange [0:1.2e7]
set logscale y
set yrange [50:1000]
# set xrange [6.4:6.42]

set datafile commentschars "#"
set label "SP" at graph 0.47, 1.1
set xlabel 'Time, UT'

DIR = sprintf("fits_data/%s/SP/dat", date)
files = system(sprintf("python3 -c \"import glob,os; print(' '.join(f for f in sorted(glob.glob('%s/*.csv')) if '%s' <= os.path.basename(f).split('T')[-1].split('.')[0] <= '%s'))\"", DIR, fits_time_start, fits_time_end))

splot for [f in files] f using 1:($2/1e6):3 w pm3d