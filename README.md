# CAMM SciCat

Connect to the scicat frontend in your browser at:

<https://scicat-ciren.isaac.utk.edu>

> [!IMPORTANT]
> The web GUI is **only** accessible from the UTK VPN to members of the
> `ciren-scicat` AD group.
> 
> - [Click here][vpn] to learn how to set up and log in to the VPN.
> - Let your CIREN facilitator know (by email) if you need to be added to the
>   `ciren-scicat` AD group.

[vpn]: https://utk.teamdynamix.com/TDClient/2277/OIT-Portal/KB/Article/130338/Virtual-Private-Network-VPN-User-Guide

> [!NOTE]
> Note that the base url for connecting the CLI (below) is different from the
> one used in the browser to connect to the web GUI:
>
> ```
> https://scicat-ciren.cn.isaac.utk.edu/api/v3
>                      ^^              ^^^^^^^
> ```


## Installation

```sh
conda env create -f environment.yml
conda activate camm-scicat
pip install .
```

> [!TIP]
> The `cammcat` CLI is installed in a conda environment on the ISAAC-NG
> cluster:
>
> ```sh
> module load miniconda
> conda activate /lustre/isaac24/proj/UTK0487/conda/envs/camm-scicat
> ```


## Usage

    usage: cammcat [-h] [--log-level LOG_LEVEL] [--config-file CONFIG_FILE]
                   [--scicat-base-url BASE_URL] [--dry-run]
                   {help,add,attach,create,config,model,show,login,list,list-files,update} ...

    positional arguments:
      {help,add,attach,create,config,model,show,login,list,list-files,update}

    options:
      -h, --help            show this help message and exit
      --log-level LOG_LEVEL
      --config-file CONFIG_FILE
      --scicat-base-url BASE_URL
      --dry-run, -n


## Setup

> [!IMPORTANT]
> The **cammcat** and **pyscicat** packages use python **requests** to
> communicate with the SciCat REST API. Since we are still using a self-signed
> cert, you will have to provide this to **requests** or it will not connect.
> We have included a copy of the public cert, which you must provide via the
> `CURL_CA_BUNDLE` env variable in order for **requests** to connect:
>
> ```sh
> export CURL_CA_BUNDLE="${PWD}/certs/scicat.crt"
> ```

> [!IMPORTANT]
> Authenticate with **either** a token or your LDAP username and password.
> A token is preferred and takes precedence when both are provided. Env
> variables take precedence over the config file.

Optional config file:

```sh
tee cammconfig.py << EOF
# ========================================================================
# Specify the path to this file:
#
#   cammcat --config-file /path/to/config.py
#
# Or set the env variable:
#
#   export CAMM_CONFIG_FILE="/path/to/config.py"
# ========================================================================

# ========================================================================
# Client settings
# ========================================================================
# base_url = 'https://scicat-ciren.cn.isaac.utk.edu/api/v3'

# Authenticate with a token (preferred) ...
# token = '<token from web GUI>'

# ... or with your LDAP credentials:
# username = '<NetID>'
# password = '<Password>'

# ========================================================================
# Data repository
# ========================================================================
datalake="/path/to/camm/data/lake"

# ========================================================================
# Dataset settings
# ========================================================================
# owner vs contact ??? ~> PI? ~> createdBy?
contactEmail = '<NetID>@utk.edu'                          # Required
creationLocation = 'University of Tennessee, Knoxville'   # Required
creationTime = None                                       # Required
owner = '<Your Name>'                                     # Required
principalInvestigator = '<Name of PI>'                    # Required
ownerGroup = 'CAMM'                                       # Required
# sourceFolder = None                                     # Required, use cammcat add --sourceFolder /path/to/dataset
# accessGroups = []
# classification = None
# createdAt = None
# createdBy = None
# dataFormat = None
# datasetName = None
# description = None
# endTime = None
# history = []
# instrumentGroup = None
# instrumentId = None
# isPublished = False
# keywords = []
# license = None
# numberOfFiles = None
# numberOfFilesArchived = -1
# orcidOfOwner = '0000-0000-0000-0000'
# ownerEmail = '<NetID>@utk.edu'
# packedSize = -1
# pid = None
# proposalId = None
# sampleId = None
# scientificMetadata = {}
# sharedWith = []
# size = None
# sourceFolderHost = None
# techniques = []
# type_ = 'raw'                                           # aka 'type'
# updatedAt = None
# updatedBy = None
# validationStatus = None
EOF
```

Optional environment variables:

```sh
tee -a .env << EOF
# Environment variables override config.py
export CAMM_CONFIG_FILE="${PWD}/cammconfig.py"
export CAMM_DATALAKE="/path/to/camm/data/lake"
export CAMM_BASE_URL="https://scicat-ciren.cn.isaac.utk.edu/api/v3"
# Authenticate with a token (preferred) ...
export CAMM_TOKEN="<token from web GUI>"
# ... or with your LDAP credentials:
# export CAMM_USERNAME="<NetID>"
# export CAMM_PASSWORD="<Password>"
export CURL_CA_BUNDLE="${PWD}/certs/scicat.crt"
EOF
```

Then

```sh
source .env
```


## Authentication

You can authenticate with either a token or your LDAP username and password.
A token takes precedence if both are set.

### Token

Log in to the web GUI with your UTK NetID and password, then copy the token
from your user menu (settings). Alternatively, open your browser's DevTools,
find the login request to `/api/v3/auth/ldap` in the Network tab, and copy the
`id` field from the response.

```sh
export CAMM_TOKEN="<token from web GUI>"
```

The CLI sends the token as `Authorization: Bearer <token>`. A leading
`Bearer ` in the copied value is optional.

Tokens expire. SciCat's default lifetime is one hour, though your server may
use a different value. If requests start returning `401`, log in to the web
GUI again and copy a fresh token.

### Username and password

```sh
export CAMM_USERNAME="<NetID>"
export CAMM_PASSWORD="<Password>"
```

The client logs in via LDAP and exchanges the credentials for a token.

### Verify

```sh
cammcat login
```

This uses the configured token or credentials to make a test request to
SciCat and reports an error if authentication fails.


## Examples


**List all datasets:**

```sh
cammcat list
```

Output:

```
pid	                                                    datasetName
PID.SAMPLE.PREFIX/4db51a19-2a6d-493a-a84e-22990848ecf8	example/dataset
```

**Show a specific dataset**

```sh
cammcat show <PID>
```

Output:

```json
{
  "ownerGroup": "CAMM",
  "accessGroups": [
    "CAMM"
  ],
...
}
```

**Create a new dataset**

```sh
cammcat add --sourceFolder </path/to/dataset-directory>
```

Output (PID of dataset):

```
PID.SAMPLE.PREFIX/6a8afda8-4a15-4935-885a-5a426757a141
```

Bugs
========================================================================

`pip install pyscicat>=0.4.8`
: The pypi package was udpated on May 28, 2025; the github repo still shows
  most recent release as 0.4.8, but changes have been added since then.
: Solution: use `pip install git+https:https://github.com/SciCatProject/pyscicat`


Acknowledgements
========================================================================

This material is based upon work suupported by the U.S. National Science
Foundation (NSF) under Grant OAC-2230106.

Any opinions, findings, and conclusions or recommendations expressed in this
material are those of the author(s) and do not necessarily reflect the views of
the National Science Foundation.

<!-- END -->
