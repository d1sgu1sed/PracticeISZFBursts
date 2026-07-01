# plotter_sp_90_190.gp
# Запуск: gnuplot -c plotter_sp_90_190.gp <output_dir> <date> <time_start> <time_end>
# Пример:
#   gnuplot -c plotter_sp_90_190.gp . 20250621 015000 025000

output_dir      = ARG1
date            = ARG2
fits_time_start = ARG3
fits_time_end   = ARG4

min_time = (ARG3[1:2] + 0) * 3600 + (ARG3[3:4] + 0) * 60 + (ARG3[5:6] + 0)
max_time = (ARG4[1:2] + 0) * 3600 + (ARG4[3:4] + 0) * 60 + (ARG4[5:6] + 0)

# Скачать данные SP50_3000M
cmd = sprintf("python3 download_fits.py --source sp --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print cmd
system(cmd)

# Извлечь одномерные профили на частотах 90–190 МГц с шагом 20
sp_dat_dir = sprintf("fits_data/%s/SP/dat", date)
sp_lines   = sprintf("fits_data/%s/SP/dat/sp_lines_%s.dat", date, date)
sp_info    = system(sprintf("python3 download_fits.py --sp-lines '%s' '%s' --sp-freqs 90,110,130,150,170,190 --time-start %s --time-end %s", sp_dat_dir, sp_lines, fits_time_start, fits_time_end))
sp_nfreq   = word(sp_info, 1) + 0

set terminal pngcairo size 2700,800 enhanced font 'arial, 28' lw 2

set palette defined (0  0.0 0.0 0.5, 1  0.0 0.0 1.0, 2  0.0 0.5 1.0, 3  0.0 1.0 1.0,\
     4  0.5 1.0 0.5, 5  1.0 1.0 0.0, 6  1.0 0.5 0.0, 7  1.0 0.0 0.0, 8  0.5 0.0 0.0)

outfile = sprintf("%s/SP_90_190_%s.png", output_dir, date)
print(outfile)
set output outfile

set title sprintf("SP 90–190 МГц. Дата: %s", date)
set xlabel 'Time, UT'
set ylabel 'Intensity'

set xdata time
set timefmt "%s"
set format x "%H:%M:%S"
set xrange [min_time:max_time]
set logscale y
set autoscale y
set grid
set key outside right font "arial, 20"
set datafile commentschars "#"
unset colorbox

nsteps = (sp_nfreq > 1) ? sp_nfreq - 1 : 1
plot for [i=0:sp_nfreq-1] sp_lines \
    index i using 1:3 w lines lw 2 \
    lc palette frac (i * 1.0 / nsteps) \
    title sprintf('%.1f MHz', word(sp_info, i + 2) + 0.0)
