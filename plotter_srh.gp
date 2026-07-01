set terminal pngcairo size 2700,1500 enhanced font 'arial, 24' lw 2

set palette defined (0  0.0 0.0 0.5, 1  0.0 0.0 1.0, 2  0.0 0.5 1.0, 3  0.0 1.0 1.0,\
     4  0.5 1.0 0.5, 5  1.0 1.0 0.0, 6  1.0 0.5 0.0, 7  1.0 0.0 0.0, 8  0.5 0.0 0.0)

# input_dir = ARG1
output_dir = ARG1
date = ARG2
# Время начала и конца измерений (формат HHMMSS)
fits_time_start = ARG3
fits_time_end = ARG4

# Скачать SRH данные через download_fits.py
fits_cmd = sprintf("python3 download_fits.py --source srh --date %s --time-start %s --time-end %s", date, fits_time_start, fits_time_end)
print fits_cmd
system(fits_cmd)

outfile = sprintf("%s/srh_%s.png", output_dir, date)
print outfile
set output outfile

DAT_DIR = sprintf("fits_data/%s/SRH/dat", date)
awk_script = "./filter_srh.awk"

combined = sprintf("%s/srh_combined_%s.dat", output_dir, date)
csv_files = system(sprintf("python3 -c \"import glob,os; print(' '.join(f for f in sorted(glob.glob('%s/*.csv')) if '%s' <= os.path.basename(f).split('T')[-1].split('.')[0] <= '%s'))\"", DAT_DIR, fits_time_start, fits_time_end))
cmd = sprintf("cat %s | awk -f %s > %s", csv_files, awk_script, combined)
print(cmd)
system(cmd)

NFREQ = 16
array FREQS[NFREQ]
FREQS[1]=2.8;  FREQS[2]=3.0;  FREQS[3]=3.2;  FREQS[4]=3.4
FREQS[5]=3.6;  FREQS[6]=3.8;  FREQS[7]=4.0;  FREQS[8]=4.2
FREQS[9]=4.4;  FREQS[10]=4.6; FREQS[11]=4.8; FREQS[12]=5.0
FREQS[13]=5.2; FREQS[14]=5.4; FREQS[15]=5.6; FREQS[16]=5.8

set datafile separator " "
set xdata time
set timefmt "%s"
set format x "%H:%M:%S"
set xlabel "Time, UT"
set ylabel "Correlation coefficient"
set title sprintf("SRH Correlation. Date: %s", date)
set key outside right
set grid

unset colorbox
plot for [i=0:NFREQ-1] combined index i \
    using 1:3 w lines lw 1.5 lc palette frac (i*1.0/(NFREQ-1)) \
    title sprintf("%.1f GHz", FREQS[i+1])
