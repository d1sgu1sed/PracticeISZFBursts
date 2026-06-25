# plotter_burst.gp
# Запуск: gnuplot -c plotter_burst.gp <burst_file> [output_dir] [riometer_dir]
#
# Пример:
#   gnuplot -c plotter_burst.gp "bursts/burst_20170526_0424_(-60,140)kHz.txt" . /path/to/riometer/2017

burst_file = ARG1
output_dir = ARGC >= 2 ? ARG2 : "."
riometer_dir = ARGC >= 3 ? ARG3 : ""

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

# Скачать и обработать данные SP
cmd = sprintf("python3 download_fits.py --source sp2_24 --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print cmd
system(cmd)

cmd = sprintf("python3 download_fits.py --source sp3_24 --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print cmd
system(cmd)

cmd = sprintf("python3 download_fits.py --source sp4_8 --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print cmd
system(cmd)

# Пути к исходным CSV
sp2_file = sprintf("fits_data/%s/SP2_24/dat/sp2_24_%s.csv", date, date)
sp3_file = sprintf("fits_data/%s/SP3_24/dat/sp3_24_%s.csv", date, date)
sp4_file = sprintf("fits_data/%s/SP4_8/dat/sp4_8_%s.csv", date, date)

has_sp2 = system("test -f '" . sp2_file . "' && echo 1 || echo 0") + 0
has_sp3 = system("test -f '" . sp3_file . "' && echo 1 || echo 0") + 0
has_sp4 = system("test -f '" . sp4_file . "' && echo 1 || echo 0") + 0

# Транспонировать CSV в блоки по частотам
sp2_lines = sprintf("fits_data/%s/SP2_24/dat/sp2_24_%s_lines.dat", date, date)
sp3_lines = sprintf("fits_data/%s/SP3_24/dat/sp3_24_%s_lines.dat", date, date)
sp4_lines = sprintf("fits_data/%s/SP4_8/dat/sp4_8_%s_lines.dat", date, date)

sp2_nfreq = 0
sp3_nfreq = 0
sp4_nfreq = 0
sp2_info = ""
sp3_info = ""
sp4_info = ""

if (has_sp2) {
    sp2_info = system(sprintf("python3 download_fits.py --transpose '%s' '%s'", sp2_file, sp2_lines))
    sp2_nfreq = word(sp2_info, 1) + 0
}

if (has_sp3) {
    sp3_info = system(sprintf("python3 download_fits.py --transpose '%s' '%s'", sp3_file, sp3_lines))
    sp3_nfreq = word(sp3_info, 1) + 0
}

if (has_sp4) {
    sp4_info = system(sprintf("python3 download_fits.py --transpose '%s' '%s'", sp4_file, sp4_lines))
    sp4_nfreq = word(sp4_info, 1) + 0
}

total_nfreq = sp2_nfreq + sp3_nfreq + sp4_nfreq
if (total_nfreq == 0) { total_nfreq = 1 }

sp2_offset = 0
sp3_offset = sp2_nfreq
sp4_offset = sp2_nfreq + sp3_nfreq

# Риометр (опционально, ARG3)
has_riometer = 0
riometer_csv = ""
riometer_freq = ""

if (strlen(riometer_dir) > 0) {
    riometer_file = word(system(sprintf("ls '%s'/%s_*riometer.dat* 2>/dev/null | head -1", riometer_dir, date)), 1)
    if (strlen(riometer_file) > 0) {
        riometer_csv = sprintf("fits_data/%s/riometer_%s.csv", date, date)
        cmd = sprintf("python3 download_fits.py --riometer '%s' '%s' '%s' --freq-range 155 163", riometer_file, burst_file, riometer_csv)
        print cmd
        riometer_info = system(cmd)
        rio_freq_val = word(riometer_info, 1) + 0.0
        if (rio_freq_val > 0) {
            has_riometer = 1
            riometer_freq = word(riometer_info, 1)
            print sprintf("Riometer: выбрана частота %s МГц (corr=%s)", riometer_freq, word(riometer_info, 2))
        }
    } else {
        print sprintf("Riometer: файл не найден в %s для даты %s", riometer_dir, date)
    }
}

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
set xlabel "Время, UT, часы"
set ylabel "Интенсивность SP"
set y2label "Power rel. up."
set y2tics
xmin = burst_min_h - margin_h / 5.0
xmax = burst_max_h + margin_h / 5.0
set xrange [xmin:xmax]
set autoscale y
set autoscale y2
set grid
set key outside right font "arial,14"
set datafile commentschars "#"
unset colorbox

# Построение графика
plot_cmd = ""

if (sp2_nfreq > 0) {
    do for [i=0:sp2_nfreq-1] {
        frac = (sp2_offset + i) * 1.0 / total_nfreq
        f = word(sp2_info, i + 2)
        if (strlen(plot_cmd) > 0) { plot_cmd = plot_cmd . ", " }
        plot_cmd = plot_cmd . sprintf("'%s' index %d using ($1/3600):3 w lines lw 1.5 lc palette frac %.4f title '%s GHz (SP2)'", sp2_lines, i, frac, f)
    }
}

if (sp3_nfreq > 0) {
    do for [i=0:sp3_nfreq-1] {
        frac = (sp3_offset + i) * 1.0 / total_nfreq
        f = word(sp3_info, i + 2)
        if (strlen(plot_cmd) > 0) { plot_cmd = plot_cmd . ", " }
        plot_cmd = plot_cmd . sprintf("'%s' index %d using ($1/3600):3 w lines lw 1.5 lc palette frac %.4f title '%s GHz (SP3)'", sp3_lines, i, frac, f)
    }
}

if (sp4_nfreq > 0) {
    do for [i=0:sp4_nfreq-1] {
        frac = (sp4_offset + i) * 1.0 / total_nfreq
        f = word(sp4_info, i + 2)
        if (strlen(plot_cmd) > 0) { plot_cmd = plot_cmd . ", " }
        plot_cmd = plot_cmd . sprintf("'%s' index %d using ($1/3600):3 w lines lw 1.5 lc palette frac %.4f title '%s GHz (SP4)'", sp4_lines, i, frac, f)
    }
}

# Радиовсплеск — толстая чёрная линия на оси y2
if (strlen(plot_cmd) > 0) { plot_cmd = plot_cmd . ", " }
plot_cmd = plot_cmd . sprintf("'%s' every ::1 using 3:4 axes x1y2 w lines lw 3 lc rgb '#000000' title 'Power rel. up.'", burst_file)

# Риометр — толстая синяя линия, нормированная на диапазон y2
if (has_riometer) {
    stats riometer_csv using 2 nooutput
    rio_min = STATS_min
    rio_max = STATS_max
    stats burst_file every ::1 using 4 nooutput
    bst_min = STATS_min
    bst_max = STATS_max
    rio_range = rio_max - rio_min
    if (rio_range == 0) { rio_range = 1 }
    plot_cmd = plot_cmd . sprintf(", '%s' using 1:(%g + ($2 - %g) / %g * %g) axes x1y2 w lines lw 3 lc rgb '#0000FF' title 'Riometer %s MHz'", riometer_csv, bst_min, rio_min, rio_range, bst_max - bst_min, riometer_freq)
}

eval("plot " . plot_cmd)
