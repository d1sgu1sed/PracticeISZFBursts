set terminal pngcairo size 2700,1500 enhanced font 'arial, 30' lw 2

set palette defined (0  0.0 0.0 0.5, 1  0.0 0.0 1.0, 2  0.0 0.5 1.0, 3  0.0 1.0 1.0,\
     4  0.5 1.0 0.5, 5  1.0 1.0 0.0, 6  1.0 0.5 0.0, 7  1.0 0.0 0.0, 8  0.5 0.0 0.0)

input_dir=ARG1
output_dir=ARG2
date=ARG3
YEAR=date[1:4]
# Время начала и конца измерений (формат HHMMSS)
fits_time_start = ARG4
fits_time_end = ARG5
min_time = (ARG4[1:2] + 0) * 3600 + (ARG4[3:4] + 0) * 60 + (ARG4[5:6] + 0)
max_time = (ARG5[1:2] + 0) * 3600 + (ARG5[3:4] + 0) * 60 + (ARG5[5:6] + 0)

outfile = sprintf("%s/riom_%s.png", output_dir, date)
print(outfile)
set output outfile
set key noautotitle

# file = sprintf("%s/%s/%s_0200_riometer.dat.gz", input_dir, YEAR, date);
file = sprintf("%s/%s_0000_riometer.dat", input_dir, date);

set multiplot layout 2,1\
    margins 0.1,0.85,0.12,0.95\
    spacing 0.1,0.15

set datafile separator " "
set xdata time
set timefmt "%s"
set format x "%H:%M:%S"
set cbrange [0:1]
set xrange [min_time:max_time]
set view map

label1 = sprintf("Riometer. Date: %s", date)
set label label1 at graph 0.35, 1.1
set xlabel "Time, UT"
set ylabel "Frequency, MHz"

debug_outfile = sprintf("%s/debug_filtered_data.txt", output_dir)

# dump_cmd = sprintf("gawk \"NF==0 { next; } $1 > 10.0 { exit; } $1 >= 1.0 { y_idx = idx %% 2048; if (y_idx == 0 && idx > 0) { print \\\"\\\"; } print $1, y_idx, $5; idx++; }\" \"%s\" > \"%s\"", file, debug_outfile)
awk_script = "./filter.awk"
dump_cmd = sprintf("cat \"%s\" | awk -f %s > \"%s\"", file, awk_script, debug_outfile)
system(dump_cmd)

set yrange [0:250]

stats debug_outfile every :::0:250:0 using 3 nooutput
freq_lo = STATS_min
freq_hi = STATS_max

set ytics ()
do for [i=0:10] {
    y = i * 250.0 / 10
    f = freq_lo + (freq_hi - freq_lo) * i / 10.0
    set ytics add (sprintf("%.1f", f) y)
}

splot debug_outfile using ($1*3600):2:4 w pm3d


# SP part
# Скачать SP данные через download_fits.py
fits_cmd = sprintf("python3 download_fits.py --source sp --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print fits_cmd
system(fits_cmd)

unset label
unset cbrange
set ytics (100, 200, 300, 400, 500, 1000)
set cbrange [0:1.2e7]
set logscale y
set yrange [50:200]
# set xrange [6.4:6.42]

set datafile commentschars "#"
set label "SP" at graph 0.47, 1.1
set xlabel 'Time, UT'

DIR = sprintf("fits_data/%s/SP/dat", date)
files = system(sprintf("python3 -c \"import glob,os; print(' '.join(f for f in sorted(glob.glob('%s/*.csv')) if '%s' <= os.path.basename(f).split('T')[-1].split('.')[0] <= '%s'))\"", DIR, fits_time_start, fits_time_end))

splot for [f in files] f using 1:($2/1e6):3 w pm3d