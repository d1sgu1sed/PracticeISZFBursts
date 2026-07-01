from astropy.io import fits
from ftplib import FTP
import numpy as np
import requests
import os
import argparse
import glob

URL = "ftp.rao.istp.ac.ru"


def write_gnuplot_matrix(f, matrix, frequencies, times):
    f.write(f'{len(times)}')
    for t in times:
        f.write(f' {t}')
    f.write('\n')
    for i, freq in enumerate(frequencies):
        f.write(f'{freq}')
        for val in matrix[i]:
            f.write(f' {val}')
        f.write('\n')


def ftp_list_files(folder):
    ftp = FTP(URL)
    ftp.login()
    try:
        files = ftp.nlst(folder)
    except Exception:
        files = []
    ftp.quit()
    return files


def file_time_seconds(filename):
    base = filename.split('.')[0]
    if 'T' in base:
        t_part = base.split('T')[-1]
    else:
        t_part = base.split('_')[-1]
    h = int(t_part[0:2])
    m = int(t_part[2:4])
    s = int(t_part[4:6]) if len(t_part) >= 6 else 0
    return h * 3600 + m * 60 + s


def filter_files_by_time(files, time_start, time_end):
    files = sorted(files, key=lambda f: file_time_seconds(f.split('/')[-1]))
    result = []
    for i, path in enumerate(files):
        file_start = file_time_seconds(path.split('/')[-1])
        if i + 1 < len(files):
            file_end = file_time_seconds(files[i + 1].split('/')[-1])
        else:
            file_end = 86400
        if time_end is not None and file_start > time_end:
            continue
        if time_start is not None and file_end <= time_start:
            continue
        result.append(path)
    return result


def download_file(remote_path, local_path):
    if os.path.exists(local_path):
        print(f'Пропуск загрузки (файл уже есть): {local_path}')
        return
    response = requests.get(f'https://{URL}/{remote_path}')
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    with open(local_path, 'wb') as f:
        f.write(response.content)


def process_sp(date, time_start, time_end):
    year, month, day = date[:4], date[4:6], date[6:]
    sp_folder = f'SP/SP50_3000M/RawData/{year}/{month}/{day}'
    files = ftp_list_files(sp_folder)
    sp_files = [s for s in files if s.startswith(f'{sp_folder}/spectro503000M_{date}')]

    if not sp_files:
        print(f'SP: данных нет для {date} ({URL}/{sp_folder})')
        return

    sp_files = filter_files_by_time(sp_files, time_start, time_end)

    sp_dir = f'fits_data/{date}/SP'
    dat_dir = f'{sp_dir}/dat'
    for remote_path in sp_files:
        filename = remote_path.split('/')[-1]
        local_path = f'{sp_dir}/{filename}'
        download_file(remote_path, local_path)

        basename = filename.split('.')[0]
        with fits.open(local_path) as fits_file:
            data = fits_file[1].data
            frequencies = fits_file[2].data['frequency'][0]
            times = fits_file[3].data['time'][0]

            os.makedirs(dat_dir, exist_ok=True)
            with open(f'{dat_dir}/{basename}.csv', 'w') as f:
                f.write('# time frequency I V\n')
                for t_idx in range(len(times)):
                    t = times[t_idx]
                    for f_idx, freq in enumerate(frequencies):
                        f.write(f'{t} {freq} {data["dataI"][f_idx][t_idx]} {data["dataV"][f_idx][t_idx]}\n')
                    f.write('\n')

        print(f'SP: {basename}.csv записан ({len(times)} отсчётов)')


def process_srh(date, time_start, time_end):
    year, month, day = date[:4], date[4:6], date[6:]
    srh_folder = f'SRH/SRH0306/{year}/{month}/{day}'
    files = ftp_list_files(srh_folder)
    srh_files = [s for s in files if s.startswith(f'{srh_folder}/srh_0306_{date}')]

    if not srh_files:
        print(f'SRH: данных нет для {date} ({URL}/{srh_folder})')
        return

    srh_dir = f'fits_data/{date}/SRH'
    dat_dir = f'{srh_dir}/dat'
    srh_files = filter_files_by_time(srh_files, time_start, time_end)

    for remote_path in srh_files:
        filename = remote_path.split('/')[-1]
        local_path = f'{srh_dir}/{filename}'
        download_file(remote_path, local_path)

        basename = filename.split('.')[0]
        with fits.open(local_path) as fits_file:
            data = fits_file[1].data

            frequencies = data['frequency'].astype(float)
            num_freqs = len(frequencies)
            num_times = data['time'].shape[1]
            num_antennas = len(fits_file[3].data['ant_index'])
            num_pairs = len(fits_file[4].data['ant_A'])

            ant_indices = fits_file[3].data['ant_index']
            ant_a = fits_file[4].data['ant_A']
            ant_b = fits_file[4].data['ant_B']
            idx_to_pos = {idx: pos for pos, idx in enumerate(ant_indices)}
            pos_a = np.array([idx_to_pos[a] for a in ant_a])
            pos_b = np.array([idx_to_pos[b] for b in ant_b])

            time = data['time']

            time_mask = np.ones(num_times, dtype=bool)
            if time_start is not None:
                time_mask &= time[0] >= time_start
            if time_end is not None:
                time_mask &= time[0] <= time_end
            t_indices = np.where(time_mask)[0]
            num_filtered = len(t_indices)

            try:
                amp_lcp_raw = data['amp_c_lcp'].reshape(num_freqs, num_times, num_antennas).astype(float)[:, t_indices, :]
                amp_rcp_raw = data['amp_c_rcp'].reshape(num_freqs, num_times, num_antennas).astype(float)[:, t_indices, :]
                amp_col_name = 'amp_c'
            except (KeyError, ValueError):
                amp_lcp_raw = data['amp_lcp'].reshape(num_freqs, num_times, num_antennas).astype(float)[:, t_indices, :]
                amp_rcp_raw = data['amp_rcp'].reshape(num_freqs, num_times, num_antennas).astype(float)[:, t_indices, :]
                amp_col_name = 'amp'

            vis_lcp = data['vis_lcp'].reshape(num_freqs, num_times, num_pairs)[:, t_indices, :]
            vis_rcp = data['vis_rcp'].reshape(num_freqs, num_times, num_pairs)[:, t_indices, :]
            time = time[:, t_indices]

            # ρ = |V_ij| / sqrt(A_i * A_j), averaged over pairs
            denom_lcp = np.sqrt(amp_lcp_raw[:, :, pos_a] * amp_lcp_raw[:, :, pos_b])
            denom_rcp = np.sqrt(amp_rcp_raw[:, :, pos_a] * amp_rcp_raw[:, :, pos_b])

            with np.errstate(divide='ignore', invalid='ignore'):
                corr_lcp = np.where(denom_lcp > 0, np.abs(vis_lcp) / denom_lcp, np.nan)
                corr_rcp = np.where(denom_rcp > 0, np.abs(vis_rcp) / denom_rcp, np.nan)

            corr = np.nanmean((corr_lcp + corr_rcp) / 2, axis=2)

            mean_amp_lcp = np.nanmean(amp_lcp_raw, axis=2)
            mean_amp_rcp = np.nanmean(amp_rcp_raw, axis=2)

            os.makedirs(dat_dir, exist_ok=True)
            with open(f'{dat_dir}/{basename}.csv', 'w') as f:
                for freq_idx in range(num_freqs):
                    f.write(f'# frequency = {frequencies[freq_idx]}\n')
                    f.write(f'# time corr {amp_col_name}_lcp {amp_col_name}_rcp\n')
                    for t_idx in range(num_filtered):
                        f.write(f'{time[freq_idx][t_idx]} '
                                f'{corr[freq_idx][t_idx]} '
                                f'{mean_amp_lcp[freq_idx][t_idx]} '
                                f'{mean_amp_rcp[freq_idx][t_idx]}\n')
                    if freq_idx < num_freqs - 1:
                        f.write('\n\n')
        print(f'SRH: {basename}.csv записан ({num_filtered}/{num_times} отсчётов)')


def process_sp2_24(date, time_start, time_end):
    year = date[:4]
    sp_folder = f'SP/SP2_24/{year}'
    files = ftp_list_files(sp_folder)
    sp_files = [s for s in files if s.split('/')[-1].startswith(f'smf_{date}_')]

    if not sp_files:
        print(f'SP2_24: данных нет для {date}')
        return None

    sp_files = filter_files_by_time(sp_files, time_start, time_end)
    if not sp_files:
        print(f'SP2_24: нет файлов в указанном временном диапазоне')
        return None

    sp_dir = f'fits_data/{date}/SP2_24'
    os.makedirs(sp_dir, exist_ok=True)

    freq_data = {}

    for remote_path in sp_files:
        filename = remote_path.split('/')[-1]
        local_path = f'{sp_dir}/{filename}'
        download_file(remote_path, local_path)

        with fits.open(local_path) as hdul:
            if len(hdul) < 2:
                print(f'SP2_24: пропуск {filename} (нет BinTable)')
                continue
            tbl = hdul[1].data
            for i in range(len(tbl)):
                freq = float(tbl['FREQUENCY'][i])
                t = tbl['TIME'][i].astype(float)
                rcp = tbl['RCP'][i].astype(float)
                lcp = tbl['LCP'][i].astype(float)
                if freq not in freq_data:
                    freq_data[freq] = ([], [], [])
                freq_data[freq][0].append(t)
                freq_data[freq][1].append(rcp)
                freq_data[freq][2].append(lcp)

    if not freq_data:
        print(f'SP2_24: нет валидных данных для {date}')
        return None

    frequencies_hz = sorted(freq_data.keys())
    frequencies_ghz = np.array(frequencies_hz) / 1e9

    merged = {}
    for freq in frequencies_hz:
        t_list, rcp_list, lcp_list = freq_data[freq]
        all_t = np.concatenate(t_list)
        all_rcp = np.concatenate(rcp_list)
        all_lcp = np.concatenate(lcp_list)
        order = np.argsort(all_t)
        all_t = all_t[order]
        intensity = (all_rcp[order] + all_lcp[order]) / 2

        mask = np.ones(len(all_t), dtype=bool)
        if time_start is not None:
            mask &= all_t >= time_start
        if time_end is not None:
            mask &= all_t <= time_end

        merged[freq] = (all_t[mask], intensity[mask])

    ref_times = merged[frequencies_hz[0]][0]
    n_times = len(ref_times)

    if n_times == 0:
        print(f'SP2_24: нет данных в указанном временном диапазоне')
        return None

    matrix = np.zeros((len(frequencies_hz), n_times))
    for i, freq in enumerate(frequencies_hz):
        t, intensity = merged[freq]
        if len(t) == n_times:
            matrix[i] = intensity
        else:
            matrix[i] = np.interp(ref_times, t, intensity)

    dat_dir = f'{sp_dir}/dat'
    os.makedirs(dat_dir, exist_ok=True)
    out_path = f'{dat_dir}/sp2_24_{date}.csv'
    with open(out_path, 'w') as f:
        f.write('# time(s) frequency(GHz) intensity\n')
        for t_idx in range(n_times):
            for f_idx in range(len(frequencies_hz)):
                f.write(f'{ref_times[t_idx]} {frequencies_ghz[f_idx]} {matrix[f_idx, t_idx]}\n')
            if t_idx < n_times - 1:
                f.write('\n')
    print(f'SP2_24: {out_path} записан ({len(frequencies_hz)} частот, {n_times} отсчётов)')
    return out_path


def process_sp3_24(date, time_start, time_end):
    year, month, day = date[:4], date[4:6], date[6:]
    sp_folder = f'SP/SP3_24/RawData/{year}/{month}/{day}'
    files = ftp_list_files(sp_folder)
    sp_files = [s for s in files if s.split('/')[-1].startswith(f'spectro324G_{date}')]

    if not sp_files:
        print(f'SP3_24: данных нет для {date}')
        return None

    sp_files = filter_files_by_time(sp_files, time_start, time_end)
    if not sp_files:
        print(f'SP3_24: нет файлов в указанном временном диапазоне')
        return None

    sp_dir = f'fits_data/{date}/SP3_24'
    os.makedirs(sp_dir, exist_ok=True)

    freq_data = {}
    frequencies_khz = None

    for remote_path in sp_files:
        filename = remote_path.split('/')[-1]
        local_path = f'{sp_dir}/{filename}'
        download_file(remote_path, local_path)

        with fits.open(local_path) as hdul:
            if len(hdul) < 3:
                print(f'SP3_24: пропуск {filename} (неожиданная структура)')
                continue
            tbl = hdul[1].data
            if frequencies_khz is None:
                frequencies_khz = hdul[2].data['frequency'][0].astype(float)

            for i in range(len(tbl)):
                freq = float(frequencies_khz[i])
                t = tbl['timeRCP'][i].astype(float)
                rcp = tbl['DataRCP'][i].astype(float)
                lcp = tbl['DataLCP'][i].astype(float)
                intensity = (rcp + lcp) / 2
                if freq not in freq_data:
                    freq_data[freq] = ([], [])
                freq_data[freq][0].append(t)
                freq_data[freq][1].append(intensity)

    if not freq_data:
        print(f'SP3_24: нет валидных данных для {date}')
        return None

    freq_list = sorted(freq_data.keys())
    frequencies_ghz = np.array(freq_list) / 1e6

    merged = {}
    for freq in freq_list:
        t_arrays, i_arrays = freq_data[freq]
        all_t = np.concatenate(t_arrays)
        all_i = np.concatenate(i_arrays)
        order = np.argsort(all_t)
        all_t = all_t[order]
        all_i = all_i[order]

        mask = np.ones(len(all_t), dtype=bool)
        if time_start is not None:
            mask &= all_t >= time_start
        if time_end is not None:
            mask &= all_t <= time_end

        merged[freq] = (all_t[mask], all_i[mask])

    ref_times = merged[freq_list[0]][0]
    n_times = len(ref_times)

    if n_times == 0:
        print(f'SP3_24: нет данных в указанном временном диапазоне')
        return None

    matrix = np.zeros((len(freq_list), n_times))
    for i, freq in enumerate(freq_list):
        t, intensity = merged[freq]
        if len(t) == n_times:
            matrix[i] = intensity
        else:
            matrix[i] = np.interp(ref_times, t, intensity)

    dat_dir = f'{sp_dir}/dat'
    os.makedirs(dat_dir, exist_ok=True)
    out_path = f'{dat_dir}/sp3_24_{date}.csv'
    with open(out_path, 'w') as f:
        f.write('# time(s) frequency(GHz) intensity\n')
        for t_idx in range(n_times):
            for f_idx in range(len(freq_list)):
                f.write(f'{ref_times[t_idx]} {frequencies_ghz[f_idx]} {matrix[f_idx, t_idx]}\n')
            if t_idx < n_times - 1:
                f.write('\n')
    print(f'SP3_24: {out_path} записан ({len(freq_list)} частот, {n_times} отсчётов)')
    return out_path


def process_sp4_8(date, time_start, time_end):
    year = date[:4]
    remote_path = f'SP/SP4_8/{year}/bbms/{date}.fits'
    sp_dir = f'fits_data/{date}/SP4_8'
    local_path = f'{sp_dir}/{date}.fits'
    os.makedirs(sp_dir, exist_ok=True)

    download_file(remote_path, local_path)

    try:
        hdul = fits.open(local_path)
    except Exception as e:
        print(f'SP4_8: не удалось открыть {local_path}: {e}')
        return None

    raw = hdul[0].data
    hdul.close()

    times = raw[0].copy()

    data_rows = []
    freqs = []
    for i in range(1, raw.shape[0]):
        if np.any(raw[i] != 0):
            freqs.append(raw[i, 0])
            data_rows.append(raw[i, 1:].copy())

    if not freqs:
        print(f'SP4_8: нет данных в файле')
        return None

    frequencies_ghz = np.array(freqs) / 1e3
    data = np.array(data_rows)
    times = times[1:]

    if len(times) > 0 and times[-1] == 0:
        times = times[:-1]
        data = data[:, :len(times)]

    mask = times > 0
    if time_start is not None:
        mask &= times >= time_start
    if time_end is not None:
        mask &= times <= time_end

    times = times[mask]
    data = data[:, mask]

    if len(times) == 0:
        print(f'SP4_8: нет данных в указанном временном диапазоне')
        return None

    order = np.argsort(times)
    times = times[order]
    data = data[:, order]

    dat_dir = f'{sp_dir}/dat'
    os.makedirs(dat_dir, exist_ok=True)
    n_freqs = len(freqs)
    n_times = len(times)
    out_path = f'{dat_dir}/sp4_8_{date}.csv'
    with open(out_path, 'w') as f:
        f.write('# time(s) frequency(GHz) intensity\n')
        for t_idx in range(n_times):
            for f_idx in range(n_freqs):
                f.write(f'{times[t_idx]} {frequencies_ghz[f_idx]} {data[f_idx, t_idx]}\n')
            if t_idx < n_times - 1:
                f.write('\n')
    print(f'SP4_8: {out_path} записан ({n_freqs} частот, {n_times} отсчётов)')
    return out_path


def parse_time_to_seconds(time_str):
    if ':' in time_str:
        parts = time_str.split(':')
        h = int(parts[0])
        m = int(parts[1]) if len(parts) > 1 else 0
        s = float(parts[2]) if len(parts) > 2 else 0
    else:
        h = int(time_str[0:2])
        m = int(time_str[2:4]) if len(time_str) > 2 else 0
        s = float(time_str[4:6]) if len(time_str) > 4 else 0
    return h * 3600 + m * 60 + s


def transpose_csv(input_path, output_path):
    lines = []
    with open(input_path) as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) == 3 and not parts[0].startswith('#'):
                lines.append((float(parts[0]), float(parts[1]), parts[2]))

    if not lines:
        print('0')
        return

    freqs = sorted(set(f for _, f, _ in lines))
    times = sorted(set(t for t, _, _ in lines))
    data = {(t, f): v for t, f, v in lines}

    with open(output_path, 'w') as out:
        for i, freq in enumerate(freqs):
            for t in times:
                if (t, freq) in data:
                    out.write(f'{t} {freq} {data[(t, freq)]}\n')
            if i < len(freqs) - 1:
                out.write('\n\n')

    print(str(len(freqs)) + ' ' + ' '.join(f'{f:.3f}' for f in freqs))


def process_riometer(riometer_file, burst_file, output_path,
                     freq_min_mhz=155, freq_max_mhz=163):
    import subprocess

    burst_times = []
    burst_values = []
    with open(burst_file) as f:
        next(f)
        for line in f:
            parts = line.strip().split('\t')
            if len(parts) >= 4:
                burst_times.append(float(parts[2]))
                burst_values.append(float(parts[3]))

    burst_times = np.array(burst_times)
    burst_values = np.array(burst_values)

    t_min_h = burst_times.min() - 10.0 / 60.0
    t_max_h = burst_times.max() + 10.0 / 60.0
    freq_min_hz = freq_min_mhz * 1e6
    freq_max_hz = freq_max_mhz * 1e6

    if riometer_file.endswith('.gz'):
        cat_cmd = f"gzip -dc '{riometer_file}'"
    else:
        cat_cmd = f"cat '{riometer_file}'"

    awk_filter = (
        f"awk '$1 >= {t_min_h} && $1 <= {t_max_h} && "
        f"$2 >= {freq_min_hz} && $2 <= {freq_max_hz} "
        f"{{print $1, $2, $5}}'"
    )
    result = subprocess.run(
        f"{cat_cmd} | {awk_filter}",
        shell=True, capture_output=True, text=True
    )

    if not result.stdout.strip():
        print('0')
        return

    freq_data = {}
    for line in result.stdout.strip().split('\n'):
        parts = line.split()
        if len(parts) < 3:
            continue
        t, freq, val = float(parts[0]), float(parts[1]), float(parts[2])
        if freq not in freq_data:
            freq_data[freq] = ([], [])
        freq_data[freq][0].append(t)
        freq_data[freq][1].append(val)

    if not freq_data:
        print('0')
        return

    best_freq = None
    best_corr = -1.0

    for freq in sorted(freq_data.keys()):
        t_arr = np.array(freq_data[freq][0])
        v_arr = np.array(freq_data[freq][1])
        order = np.argsort(t_arr)
        t_arr, v_arr = t_arr[order], v_arr[order]

        if len(t_arr) < 2:
            continue

        interp_v = np.interp(burst_times, t_arr, v_arr)

        if np.std(interp_v) == 0 or np.std(burst_values) == 0:
            continue

        corr = abs(np.corrcoef(burst_values, interp_v)[0, 1])
        if corr > best_corr:
            best_corr = corr
            best_freq = freq

    if best_freq is None:
        print('0')
        return

    t_arr = np.array(freq_data[best_freq][0])
    v_arr = np.array(freq_data[best_freq][1])
    order = np.argsort(t_arr)
    t_arr, v_arr = t_arr[order], v_arr[order]

    os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
    with open(output_path, 'w') as f:
        f.write(f'# riometer freq={best_freq/1e6:.2f} MHz corr={best_corr:.4f}\n')
        for i in range(len(t_arr)):
            f.write(f'{t_arr[i]} {v_arr[i]}\n')

    print(f'{best_freq / 1e6:.2f} {best_corr:.4f}')


def extract_sp_lines(dat_dir, output_path, target_freqs_mhz, time_start=None, time_end=None):
    csv_files = sorted(glob.glob(os.path.join(dat_dir, 'spectro503000M_*.csv')))
    if not csv_files:
        print('0')
        return

    freq_grid = []
    with open(csv_files[0]) as fh:
        first_t = None
        for line in fh:
            if line.startswith('#') or not line.strip():
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            t = float(parts[0])
            if first_t is None:
                first_t = t
            elif t != first_t:
                break
            freq_grid.append(float(parts[1]))

    if not freq_grid:
        print('0')
        return

    freq_arr = np.array(freq_grid)
    target_hz = np.array(target_freqs_mhz) * 1e6
    selected_hz = np.array([freq_arr[np.argmin(np.abs(freq_arr - t))] for t in target_hz])

    freq_data = {hz: [] for hz in selected_hz}

    for csv_file in csv_files:
        data = np.genfromtxt(csv_file, comments='#', invalid_raise=False)
        if data.ndim != 2 or data.shape[1] < 3:
            continue
        for hz in selected_hz:
            mask = np.abs(data[:, 1] - hz) < 1e5  # 100 kHz tolerance
            rows = data[mask]
            if time_start is not None:
                rows = rows[rows[:, 0] >= time_start]
            if time_end is not None:
                rows = rows[rows[:, 0] <= time_end]
            for row in rows:
                freq_data[hz].append((row[0], row[2]))

    n = len(selected_hz)
    selected_mhz = selected_hz / 1e6

    with open(output_path, 'w') as out:
        for i, hz in enumerate(selected_hz):
            data_sorted = sorted(freq_data[hz])
            out.write(f'# frequency = {hz / 1e6:.3f} MHz\n')
            for t, v in data_sorted:
                out.write(f'{t} {hz / 1e6:.3f} {v}\n')
            if i < n - 1:
                out.write('\n\n')

    print(str(n) + ' ' + ' '.join(f'{f:.3f}' for f in selected_mhz))


def merge_srh_csv(dat_dir, output_dir, time_start=None, time_end=None):
    csv_files = sorted(glob.glob(os.path.join(dat_dir, 'srh_0306_*.csv')))
    if not csv_files:
        print(f'merge-srh: нет CSV файлов в {dat_dir}')
        return

    filtered = filter_files_by_time(csv_files, time_start, time_end)
    if not filtered:
        print('merge-srh: нет файлов в указанном временном диапазоне')
        return

    def extract_time_str(path):
        base = os.path.basename(path).split('.')[0]
        return base.split('T')[-1] if 'T' in base else base.split('_')[-1]

    first_time = extract_time_str(filtered[0])
    last_time = extract_time_str(filtered[-1])

    freq_data = {}  # freq -> list of row strings

    for csv_file in filtered:
        current_freq = None
        with open(csv_file) as fh:
            for line in fh:
                line = line.rstrip()
                if line.startswith('# frequency'):
                    current_freq = float(line.split('=')[1].strip())
                    if current_freq not in freq_data:
                        freq_data[current_freq] = []
                elif line.startswith('#') or not line.strip():
                    continue
                else:
                    parts = line.split()
                    if len(parts) < 2 or current_freq is None:
                        continue
                    t = float(parts[0])
                    if time_start is not None and t < time_start:
                        continue
                    if time_end is not None and t > time_end:
                        continue
                    extra = (' ' + ' '.join(parts[2:])) if len(parts) > 2 else ''
                    freq_data[current_freq].append(f'{parts[0]} {current_freq} {parts[1]}{extra}')

    if not freq_data:
        print('merge-srh: нет данных в указанном диапазоне')
        return

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f'srh_combined_{first_time}_{last_time}.dat')

    freqs = sorted(freq_data.keys())
    with open(out_path, 'w') as out:
        for fi, freq in enumerate(freqs):
            for row in freq_data[freq]:
                out.write(row + '\n')
            if fi < len(freqs) - 1:
                out.write('\n\n')

    print(out_path)


def batch_srh_from_file(date_file, output_dir, margin_sec=120):
    def sec_to_hhmmss(s):
        s = max(0, min(86399, s))
        return f'{s // 3600:02d}{(s % 3600) // 60:02d}{s % 60:02d}'

    with open(date_file) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            if len(parts) < 2:
                continue
            d, m, y = parts[0].split('.')
            date = f'20{y}{m}{d}'
            for time_str in parts[1:]:
                h, mi = time_str.split(':')
                center = int(h) * 3600 + int(mi) * 60
                t_start = center - margin_sec
                t_end = center + margin_sec
                ts_str = sec_to_hhmmss(t_start)
                te_str = sec_to_hhmmss(t_end)
                print(f'\n=== {date} {time_str} [{ts_str}–{te_str}] ===')
                process_srh(date, t_start, t_end)
                dat_dir = f'fits_data/{date}/SRH/dat'
                date_out = os.path.join(output_dir, date)
                merge_srh_csv(dat_dir, date_out, t_start, t_end)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Скачивание и обработка FITS данных SRH/SP')
    parser.add_argument('--source', choices=['sp', 'srh', 'sp2_24', 'sp3_24', 'sp4_8', 'all'], default='all')
    parser.add_argument('--date')
    parser.add_argument('--time-start')
    parser.add_argument('--time-end')
    parser.add_argument('--transpose', nargs=2, metavar=('INPUT', 'OUTPUT'))
    parser.add_argument('--riometer', nargs=3, metavar=('RIO_FILE', 'BURST_FILE', 'OUTPUT'))
    parser.add_argument('--freq-range', nargs=2, type=float, default=[155, 163],
                        metavar=('MIN_MHZ', 'MAX_MHZ'))
    parser.add_argument('--sp-lines', nargs=2, metavar=('DAT_DIR', 'OUTPUT'))
    parser.add_argument('--sp-freqs', type=str, default='90,110,130,150,170,190')
    parser.add_argument('--merge-srh', nargs=2, metavar=('DAT_DIR', 'OUTPUT_DIR'),
                        help='Объединить SRH CSV файлы из DAT_DIR в один .dat файл в OUTPUT_DIR')
    parser.add_argument('--batch-srh', nargs=2, metavar=('DATE_FILE', 'OUTPUT_DIR'),
                        help='Скачать и объединить SRH данные по файлу с датами и временами')
    parser.add_argument('--margin', type=int, default=120,
                        help='Отступ в секундах от указанного времени (по умолчанию 120 = ±2 мин)')
    args = parser.parse_args()

    if args.transpose:
        transpose_csv(args.transpose[0], args.transpose[1])
        raise SystemExit(0)

    if args.sp_lines:
        time_start = parse_time_to_seconds(args.time_start) if args.time_start else None
        time_end = parse_time_to_seconds(args.time_end) if args.time_end else None
        target_freqs = [float(f) for f in args.sp_freqs.split(',')]
        extract_sp_lines(args.sp_lines[0], args.sp_lines[1], target_freqs, time_start, time_end)
        raise SystemExit(0)

    if args.merge_srh:
        time_start = parse_time_to_seconds(args.time_start) if args.time_start else None
        time_end = parse_time_to_seconds(args.time_end) if args.time_end else None
        merge_srh_csv(args.merge_srh[0], args.merge_srh[1], time_start, time_end)
        raise SystemExit(0)

    if args.batch_srh:
        batch_srh_from_file(args.batch_srh[0], args.batch_srh[1], args.margin)
        raise SystemExit(0)

    if args.riometer:
        process_riometer(args.riometer[0], args.riometer[1], args.riometer[2],
                         args.freq_range[0], args.freq_range[1])
        raise SystemExit(0)

    if not args.date:
        parser.error('--date is required when not using --transpose or --riometer')

    time_start = parse_time_to_seconds(args.time_start) if args.time_start else None
    time_end = parse_time_to_seconds(args.time_end) if args.time_end else None

    if args.source in ('sp', 'all'):
        process_sp(args.date, time_start, time_end)
    if args.source in ('srh', 'all'):
        process_srh(args.date, time_start, time_end)
    if args.source in ('sp2_24', 'all'):
        process_sp2_24(args.date, time_start, time_end)
    if args.source in ('sp3_24', 'all'):
        process_sp3_24(args.date, time_start, time_end)
    if args.source in ('sp4_8', 'all'):
        process_sp4_8(args.date, time_start, time_end)
