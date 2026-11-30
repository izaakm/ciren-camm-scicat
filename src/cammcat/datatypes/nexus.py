import h5py

# from pathlib import Path


def _get_instrument_name(file):
    try:
        value = file['MDHistoWorkspace/experiment0/instrument/name']
        return value.asstr()[0].strip()
    except KeyError as e:
        return None


def _get_instrument_date(file):
    try:
        value = file['MDHistoWorkspace/experiment0/instrument/instrument_parameter_map/date']
        return value.asstr()[0].strip()
    except KeyError as e:
        return None


def _get_sample_name(file):
    try:
        value = file['MDHistoWorkspace']['experiment0']['sample']
        # Handle both bytes (older h5py) and str (modern h5py)
        name = value.attrs['name']
        if isinstance(name, bytes):
            return name.decode().strip()
        return name.strip()
    except KeyError as e:
        return None

def _get_sample_material_temperature(file):
    try:
        value = file['MDHistoWorkspace/experiment0/sample/material/temperature']
        return value[0]
    except KeyError as e:
        return None


def _get_sample_material_pressure(file):
    try:
        value = file['MDHistoWorkspace/experiment0/sample/material/pressure']
        return value[0]
    except KeyError as e:
        return None


def get_metadata_from_nexus_file(filepath):
    '''
    Return declared ScientificMetadata fields from a NeXus file.

    Names and date are strings; temperature and pressure are floats.
    '''
    with h5py.File(filepath) as file:
        metadata = {
            'instrument_name': _get_instrument_name(file),
            'sample_name': _get_sample_name(file),
            'date': _get_instrument_date(file),
            'temperature': _get_sample_material_temperature(file),
            'pressure': _get_sample_material_pressure(file)
        }
    return metadata

