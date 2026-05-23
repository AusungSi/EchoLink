def requested_inputs(official_stats, *args):
    official_stats_lower = [stat.lower() for stat in official_stats]
    req_stats_idx = []

    if args and not isinstance(args[0], list) and args[0].lower() == 'all':
        req_stats = list(range(0, len(official_stats)))
    elif not args:
        req_stats = list(range(0, len(official_stats)))
    else:
        args_list = args[0] if isinstance(args[0], list) else list(args)
        for stat in args_list:
            if not isinstance(stat, str):
                raise ValueError(f'This measurement is not a string: "{stat}".')

            idx = [i for i, s in enumerate(official_stats_lower) if s == stat.lower()]

            if not idx:
                raise ValueError(f'Unknown measurement: "{stat}".')
            elif len(idx) > 1:
                raise ValueError(f'Ambiguous measurement: "{stat}".')
            else:
                req_stats_idx.append(idx[0])

        req_stats = req_stats_idx

    return req_stats


