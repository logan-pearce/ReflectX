ReflectX Model Suite of Exoplanet Reflected Light Spectra
=========================================================

.. image:: docs/source/images/logo-sol.png
   :width: 60 %

ReflectX is a suite of planet reflected light spectra generated from PICASO and VIRGA for detecting and characterizing directly imaged exoplanets in reflected light using MagAO-X, ELTs (ELT-PCS, ELT-ANDES and GMagAO-X), and HWO.

Currently ReflectX version 1 offers a grid of equilibrium gas giant models spanning star and planet parameters, see the Gas Giant Grid page for more. 

The ReflectX grid is offered at spectral resolution R=1000 (ReflectXGasGiantGrid-R1000.tar.gz) and R=10,000 (ReflectXGasGiantGrid-R10000.tar.gz). R=100,000 models are available on request due to very large file sizes. 

We also include bespoke models of the gas giant GJ 876 b at R = 100,000 (ReflectX-GJ876b-R100000.tar.gz) and R = 1000 (ReflectX-GJ876b-R1000.tar.gz). If you want a bespoke model of another specific planet, please email Logan Pearce lapearce@umich.edu and we’re happy to collaborate!

Finally, we produced a grid at R=1000 (ReflectXGasGiantGrid-R1000-noS8.tar.gz) that is exactly the same as the main grid only without the inclusion of sulfur (S8) clouds, which is useful for comparison with previous models that did not include sulfur hazes.

.. image:: https://zenodo.org/badge/DOI/10.5281/zenodo.24615076.svg
  :target: https://doi.org/10.5281/zenodo.24615076

`Download the models here <https://doi.org/10.5281/zenodo.24615076>`_

If you use ReflectX please cite Pearce, Batalha, and Males (in review) (<-to be updated on publication)

Complete docs and API at:
`https://reflectx.readthedocs.io/en/latest/index.html <https://reflectx.readthedocs.io/en/latest/index.html>`_

Dependencies
------------

ReflectX declares Python ``>3.9`` and the following package dependencies:

* NumPy, SciPy, and Astropy
* Matplotlib and corner
* xarray, h5py, and h5netcdf

The package also imports pandas, which is installed as a dependency of xarray.
Install ReflectX and its dependencies with:

.. code-block:: bash

   python -m pip install ReflectX



Changelog
---------

**1.0.4 (2026-09-16)**

* Added MKO Y filter

**1.0.3 (2026-09-11)**

* Addition of a few new functions for loading custom models

**1.0.2 (2026-09-09)**

* Addition of a few new functions and updated docs to correspond with submission of the model grid paper

**1.0.1 (2026-03-07)**

* Minor bug fix

**1.0.0 (2026-03-07)**

* Initial release
