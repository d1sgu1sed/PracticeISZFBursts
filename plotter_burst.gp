# plotter_burst.gp
# Запуск: gnuplot -c plotter_burst.gp <burst_file> [output_dir]
#
# Пример:
#   gnuplot -c plotter_burst.gp "bursts/burst_20170526_0424_(-60,140)kHz.txt" .
burst_file = ARG1
output_dir = ARGC >= 2 ? ARG2 : "."

# Дата и время из имени файла: burst_YYYYMMDD_HHMM_(...).txt
date = word(system("basename '" . burst_file . "' | cut -d_ -f2"), 1)
time_tag = word(system("basename '" . burst_file . "' | cut -d_ -f3"), 1)

# Временной диапазон всплеска (десятичные часы, колонка 3)
burst_min_h = system("tail -n +2 '" . burst_file . "' | awk -F'\t' '{print $3}' | sort -g | head -1") + 0.0
burst_max_h = system("tail -n +2 '" . burst_file . "' | awk -F'\t' '{print $3}' | sort -g | tail -1") + 0.0

margin_h = 10.0 / 60.0

# HHMMSS для download_fits.py
t0 = burst_min_h - margin_h
t0_h = int(t0)
t0_m = int((t0 - t0_h) * 60)
t0_s = int(((t0 - t0_h) * 60 - t0_m) * 60)
fits_time_start = sprintf("%02d%02d%02d", t0_h, t0_m, t0_s)

t1 = burst_max_h + margin_h
t1_h = int(t1)
t1_m = int((t1 - t1_h) * 60)
t1_s = int(((t1 - t1_h) * 60 - t1_m) * 60)
fits_time_end = sprintf("%02d%02d%02d", t1_h, t1_m, t1_s)

# Скачать данные SP50_3000M
cmd = sprintf("python3 download_fits.py --source sp --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print cmd
system(cmd)

# Извлечь одномерные профили на частотах 90–190 МГц с шагом 20
sp_dat_dir = sprintf("fits_data/%s/SP/dat", date)
sp_lines = sprintf("fits_data/%s/SP/dat/sp_lines_%s.dat", date, date)
sp_info = system(sprintf("python3 download_fits.py --sp-lines '%s' '%s' --sp-freqs 90,110,130,150,170,190 --time-start %s --time-end %s", sp_dat_dir, sp_lines, fits_time_start, fits_time_end))
sp_nfreq = word(sp_info, 1) + 0

total_nfreq = sp_nfreq
if (total_nfreq == 0) { total_nfreq = 1 }

# Терминал и выходной файл
set terminal pngcairo size 2700,1000 enhanced font 'arial,24' lw 2
outfile = sprintf("%s/burst_%s_%s.png", output_dir, date, time_tag)
set output outfile
print outfile

set palette defined ( \
    0 0.0 0.0 0.5, 1 0.0 0.0 1.0, 2 0.0 0.5 1.0, 3 0.0 1.0 1.0, \
    4 0.5 1.0 0.5, 5 1.0 1.0 0.0, 6 1.0 0.5 0.0, 7 1.0 0.0 0.0, \
    8 0.5 0.0 0.0)

set title sprintf("Радиовсплеск %s-%s-%s %s:%s", date[1:4], date[5:6], date[7:8], time_tag[1:2], time_tag[3:4]) font "arial,28"
set xlabel "Время, UT"
set ylabel "Интенсивность SP"
set y2label "Power rel. up."
set y2tics
xmin = (burst_min_h - margin_h / 5.0) * 3600
xmax = (burst_max_h + margin_h / 5.0) * 3600
set xdata time
set timefmt "%s"
set format x "%H:%M:%S"
set xrange [xmin:xmax]
set logscale y
set autoscale y
set autoscale y2
set grid
set key outside right font "arial,14"
set datafile commentschars "#"
unset colorbox

# Построение графика
plot_cmd = ""

if (sp_nfreq > 0) {
    nsteps = (sp_nfreq > 1) ? sp_nfreq - 1 : 1
    do for [i=0:sp_nfreq-1] {
        frac = i * 1.0 / nsteps
        f = word(sp_info, i + 2)
        if (strlen(plot_cmd) > 0) { plot_cmd = plot_cmd . ", " }
        plot_cmd = plot_cmd . sprintf("'%s' index %d using 1:3 w lines lw 1.5 lc palette frac %.4f title '%.1f MHz (SP)'", sp_lines, i, frac, f+0.0)
    }
}

# Радиовсплеск — толстая чёрная линия на оси y2
if (strlen(plot_cmd) > 0) { plot_cmd = plot_cmd . ", " }
plot_cmd = plot_cmd . sprintf("'%s' every ::1 using ($3*3600):4 axes x1y2 w lines lw 1 lc rgb '#000000' title 'Power rel. up.'", burst_file)

eval("plot " . plot_cmd)
