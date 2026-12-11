"""SmartNotebook AI — chat with your documents and turn them into study materials.

Run locally with:  streamlit run app.py
"""

import html

import streamlit as st

st.set_page_config(
    page_title="SmartNotebook AI",
    page_icon="📓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# SINGLE-FILE BUNDLE: the project's `core/` and `ui/` modules are stored below
# (compressed). On start-up they are unpacked into a temp folder and imported
# normally, so this one app.py + requirements.txt is all you need to deploy.
# ---------------------------------------------------------------------------
import base64 as _b64
import json as _json
import sys as _sys
import tempfile as _tempfile
import zlib as _zlib
from pathlib import Path as _Path

_BUNDLE = (
    "eNrdfQtDG0eW7l/pJTeL5AhZwo84SpQsxiTDxsaOwTPJAlcRUgs06BW1ZJuw3N9+v/Oo6qrqaiEckjt7PRNA6uqqU1WnTp33ud7o"
    "Tefpw05nOBkuOp367GqjlWyc8P928SSpTKaTrXf71WQ0PR/2ksF0nhyOu/PFwXSRnk2nl8nOfl2an0w2aol015tOBsNzr7Od2Ww0"
    "7HUXw+kkydLFYjg5z+onk5PJYdqbp4ss6WKwedrtJ4P5dJwcLvD3eDRcoLE8r/z6az0z3z7Ub+uL6Xj0668Artcdja4SQLe4SPNO"
    "z6YfEwyY97Y7HY+XmOpVsjuaLvvVZDCcZ4savTWRkdPJ++F8Ohmnk0Xyvjsfds9GaXYyqUxnBDuPMpp2+6kC2pWxE0CHNwHKYDhK"
    "q/UE63OBOSr4yTBLLrrzfm+KF2naumInE+6k0xksF8t52ukkw/FsOl8k3clkuuDVyqiVfjvN9IVZd3ExGp6Z1m/wkZot5letJPks"
    "mV0tLrBtfezR5D2NbYBPuotkvpwshmMsUoJ/3JtpJ53R7DryFfVJrZyvKtWTSfqxl84WyT6335vPp3MZdd49H3dbyWSa9Kbv07m8"
    "O+tmPIXnO4d7nRf7b5M2g1vBnLFSnU61Pk+z6eh9WqnWZ0CCyUJ/nUxe7H2/8+7lUefF886bnaO/4U3bycPkZKPfXXRPNvjPjFBy"
    "oihZ75/J2n6WbOFf8m5G8Gf84Q/9O5nsvHz5+h97Lzp7Px/tHRzuvz44BFDXJxv1WX9wAvTHX/1p76P+ufi4ONm4OZm82vm58/3+"
    "y73O4f5/7XVePcc7243868POm723nXdvXr7eeYFHzYYD++7FcnJJePTvOByL+TB9j038NNh3//bu4EcGgQbZbjRoz3rAym5vkc4z"
    "0+D13/fevtx5wzAWmhy9ftP5EY+eygPAlgHDcVIW0+SHdAwikszSefLbMs0I4ajPnaPO3/YPj16//aVz9O4tL9hTwZb0/XC6zJJx"
    "mmXd81Q7IgIzmI5G0w9by5ntKHOWRMfZuoftNAjGUL56/WLvJaA72TjnEba260+2BqNudkHYtPP3nf2XO8+xidyOpnEsCB5rXyt7"
    "tAUilMafz+bT4oNHXp+nJ5O9V8/3XrzYP/ihCG86Pkv7fSDLVqPRJJjzti/2X6Hll0+fyTq+6n50tjWZDpJsupz30mSRflzk+5At"
    "xzhXQ2zNw4SB6IGE0YfflsPff0+Jfn+WVP7Po8Yl9v8ynWSt5DJNZxlQlTcuS4aTbNhPQWXSdGsxBGYAO7YA7HKRyivJaDgego5X"
    "5TgcHr178Utn9/XBEU4YbcvbQ0HWTqPBx+Jk0k8HyXm66AhhrUy647SV4GKoJXjSXY4W/Cn5b1DgSYqX6Vc12frW+bZlFpn+9zYF"
    "5Z2AjuutVHL/6BWBH+4NYa8+6o+or/xF/5Sa2isr6QLDF4aicotBQtBjkfCgruM4PdA/HPclzSJvcEzvnPqt0JM0BAmk7io0yxpP"
    "sBp0SP/mMmWAVuHXqtJEyfoe/8KhY6IOYu7etTW6YmkU3CITWq0lNmSeL1c+mNB9dw7TrI6NozuEpqCDKizSZtU8knSUpWaPfVTo"
    "zoady/SqEt9mHcHBmZONH/Ze7R/sd3be7Hd+3PuFese0/BavX/+Aw5638IdUODpjXOgjO/DtI/KhpeuhSHoYhuLXwbhnHbr71xnx"
    "8NXO26OD10d7z1+//tHcoTQ07XtwtVZ58NgDh6uj+/asm6UeX3f400tQNDrX2TDD5oKIDARF+C7GuRHSgj/kvqDfXXBc1AJc36SP"
    "YZf94TRBN+Os/omc0T+zaf4h+42o7CPtAswokTWHXdJvxt0J7p25NsPsUuKLTCPzGQcfP38HPq3ivfjJ4mpGR0If7Eyuask+CGx3"
    "MQV1OiSaiOVxgJ4sx7MroguTGXPCu3/be7XDFF3WYPft3s7RXnJE106y/32CzUz2fsZlepivb1IRDBj28/O9D/L5w97b5M3bfeDA"
    "LwkQONl5d/R6/wA9vto7ONJbhqmP/iOCywMcvHv5Up8DkbAI/Q6Yxujz5awff34yqX5NM1oxAbBJS6Kg0QmsPwNdhg69bV4yUCRv"
    "977fe7t3sLvnrFdlCKb/9QEO2ss9gLa7c7i782JPuyOO1C5KbMbMsmKb07IG2FIcUOJm8lk4j+jSdR8VVpwwc7LoXOCyjfYvd3za"
    "T2KdGOqRNCIbeOcdUvbuj2yP2eRbt8diw8rtWbnbZsoENaTZfvqxtA1tUDgXfcQM0KozYZks+vD85evnspK6jvsHL/Z+DtZx2P/Y"
    "kbXsmAnQDOWrijOn9fsxy+X04yz1rTtrOe5/oaM3n47S+MInIIu7PyYVbrF/kFQ2l1k636wlm+AwcOd0J4vNatU/QOX7p7dRhy4M"
    "bnAfR0Xusn+h1VwMF6PVpP22dSpfjwjxv/OCyZXf4Sv/X2ndIGr3Vx7/dRc2x6/1F1bXzTJAwvWBaHwoYfcMi1KnJoZLqS8XvSpp"
    "ygb0DfjAz3/Z+ny89Xk/+fxvrc9ftT4/9JjZzmLaORtNzyrv0x5UN7P6pN+dz7tXykPzwGdXhN4eU02cetoj1ZLzpQPaAfNLzhfo"
    "uZtxzzQShDW6Rdv4dgDlzOLRdhXiBY9TcYEjtkrAox8tDxIGrQBwDh+9cTcAabSz5WCQznm4CJACWg+ycJa8UHbYkyahGx2N0OVs"
    "mg3B9l0l0vbDvDtj3pCegmWuJ69nkJcTElGBMZO0x4pR0p1MZ8Qx4pPiy4eLYe+C5pF1B2nyYbi4yKWtTWhPIIUMtxYXpDoFW5D1"
    "5sMZS2cuK813Ma2nqnkrWToa1JiTNdIysbGurEgt6tSAhc95hf6s5o9ZhWfbWM3d+LI/pLb0IWsfzZdgn9OPINKd6SV/dLrgqXAX"
    "HVoC4Dg4YforkFjpq3r6Me1BaSDTqwinXDVT+4+Qobfz5Y5pDEYWw4wfq4BQ37VLf+oMSi/RrLWR7k8+W5EIpstF+1Gj6r9Wn08/"
    "dAZQq9DW5128nX4I2ul8cDzfvN35AVw/hKZ0eD4hOTbDm68P+JSad3zVAv27GqajPvcVWa0etNzDRcXpoCDbR97CBTs66/Yu3ff4"
    "gHSHWZp/NRiyFjzWQ280zdKK3ZfP7kFJlxPufFuFhFpuSrHZaoJ4r4eThQMhCCQWVUjpJ2Dgco63/X0rKFVONvYPDvfeHtEt9NqV"
    "zwiumkP2a87VWU3+vvPyHa6nyne1hP5ftSpA95/2AfD5RzVoEu6XEDSsQAWQ10GAFkBLXHsuKRjRocwvRXtG6Pvj/rC3cE/EuguF"
    "YbJ1VoopJe7f3aNkUn9QSyr6Yff1u4OjyoNq8v3b168cEbGf/ONvuMiTft2979t4mS7zHZYfANlysiiOhn/cW74jk+T12xdgE57/"
    "gg4cNubF3uFujfvkP13Vnl3p+iBdQIgbjVw80gXnZasA/UgBMif9Fa3HqbvqpKAJ0TafUYv2jHeBevIvtDtuQ2EXzHo/CFdDVpaX"
    "8zvSDrkSSa2qEwYckQnLfIGPdN3SoKyik5s1n/OcRerbph2e30+c+q2o9+7NC2JK8/kf7h2JIqRNB9BBB3wOF6f0ZApl8WYVOaT5"
    "miymy97FWphwL+sQn/XquSaV2KS8WUD1mS7SP3Ma1sg0T8GVsXbRURz1ulkPXA9AzL/MGzok2DRcuUYqENzteNzrVWdnkS9xt9+3"
    "0n7F585q7vUWHCb3thaVlthI/O9ZkxU+sBos7kmJUPCc1VjhSK7uKuxUdrFllaBywzgNrFoliwghasXR5pHrXUj1/gR6ASiI7Tqy"
    "dpk4bhi4YGQyuDRkaw/GgiS3mHcnWZdZwHpI8EHUcrCIAyerBMND/WJZK/njavJvbf5KxgitLsxCJX8n2wbby4FuB0u8PCfQnEH6"
    "01SGGXdBdWmttY106/GE98y98Ao6HIxzzlyUtwhVy1GoliNNLcePWvQuLvnnIk/Najldtqka7S5gn4L/V2VaMbodB86dabyFnX75"
    "Y1mTkgHsQpU/X7V63jrFmzRXIC5f0I2SF5XeFx/ewm8S88UEMsZxlhFcyGpXa+GhUUM7Ck7vjqm5Kt8a63ZrrMat5YtwN9wpx5rj"
    "+MJVyjFd1mbFUbgd43jljk82nGmebJyuakxmVlAYWgpQjFu6paVa3Z9VEeVIdTw8rd6GZsG9sQKB7OEB3zzEfhKFTnESSFpPDUUt"
    "vnK6Gi3/RBYoIm3JRnvckUFYVoBkpXxv4d4Undt0Oron1j9yyFQYaIaCliyAL2R9l+wcvPAtU+XcsHcunVcKJGSVXEGTcNCpILbm"
    "1qIVHOdfLcj2ywVZJWE9Xd5e3bWLtfGmSrFywm+RY2+Xir/L5VvquvwO9FjZ2v1KuiobWN5VdsqZ+H2LOC77HiK0c6Lda8SXZti9"
    "wjxl77T0QwnYNfBnHx0uWJzlGoGW/s9AOMUvNlO6uKWY4OGVgweuVfTl/qv9o+RxHCW85VkLJRgU9lnAYpL5ov7P6XBSmedXi48l"
    "RWyiZsctu6KnyRe4UTdOltuN7afw78Q1Q4w1taom3+YrL7cM+waF26g20TKK60zSlUnw7DTiNxYlJJ7vmGFReLP7KTv5Jq5sQAvQ"
    "tYDUEseXGAwjtNLkFBxIH9AdW1cQ3fVenclq3WOFenWP/+nVhQPq1YUH6tUtIJh43bCvEfrik6r/hKnNozUwmRE1ISR1AYh0ZKhc"
    "QJXCCcJK0B1j/Xl94SxzSi6VzjunniTm7pl7ObQKnnD0xNvhUge448CNjpb8i3YCT1658jw6TZbn683apqD35nebUKURXrpDVas3"
    "1VBlKNPEocZd2K8QizwUhBjSifDe9jf/C9p95wiv2HZ3zD9CcTBsTQGOH3YYPWiXnHXzznYwBF9uclMED0AcLFoShWi7pr7wafAy"
    "YKjDmkar2S8SEzy9V50MOav56hj1niilLuSnoB6pygHpJ3U9EIyPEBpfp/EnGidy/w+PXyPALcw1z1PCE8TjglN1DY4wGIF6rvfh"
    "BAdSLYOxUKF/O1KEiqb3ZvcwC/D/nH/0lfJ2X+JsuCUFxNOFmsh1rup7PL26R3J2eR85xqLSr8+ms4p9zsiDC5r3ta9yafBM9jmk"
    "xWufcjYIjtLufK1dvX9ec/Wm/dkqY/Y8ilpGS+kTu7BECNS/itk0JEsMr0M11rSkrk+VwgHu08wqAIYbsuZm/AU2MFGDiFcTG8CM"
    "Y9inWcPCpXT1J7fZxBxrUmSp/qTTK2sQNfLEJcRV4P0lVtuV0P5xa631C/hXuxzduZfejAVrvrXl/5X6j3uh7OIimW9M1n2fdhy/"
    "yVL6Tj6MSlGi1AWi1l/LbvrOnh7pJVhDAnyfDKfXv8Nu6lDVe+UsAS7Ozp226E8iG7ceJm9LypW+7A4bsJ58nlSJ1FxzC9bT/qrs"
    "jgm1osufu2z67ClImvM1WUpkd0uZUxfRiDktksrIvVTcV/rzT76eIvvk0H0FgG+pPEorV2FOwWVn07kXr/U9FEAUZDfsi5Op6O/w"
    "31ys4EnlzYvvEeL54vXuz/h19PNRlc3dPQ1E/tQALTICIGrKfibSpn/OU/vn78MZaajykKwu+8+C8OdRWfIVmZ/hAVkSkwWATEw8"
    "P687oV/ITOC58ep6iV3eOkhW/SBRst/3RW0z4dUDczTJljPqFA/w/XJCLriULYCNwKB0KhmQtooiFrbgF0q2yLrr4f0fdkIGnjd4"
    "5Qj70cpjVVxPDLpdmlvkd9yXOBb1ESDQsHNYF25FH2kLH2ID88gWpjmlAwu+pH2zIi0/KEpfLjqPBJFPLrRB5BM/KkY6Ob0YR5Gc"
    "wQC2805XTMilute2qYk6ZP/xC9c5EuJ6nnXhKT38Pe2Y6Vd8/7Rcza8qWgTnz4D7V4yLmB7wbcKqUzo9wBXy3nZiriV5xAQci8km"
    "oeN4imDaZ0qYoPhcIU9sDp5F0oTZqNsjenFC/zjhwEMiZvVcvatvz9N6tjyrzE82jv/3ycmH+snJVgK6e3J8cnJ6+oW82qFf1J5D"
    "B4ZEJZO6dTdRsljhDoFZyL2gOIImxy3EZ5/mTvu6krJyFd//iM+vuvFHl/Hv+nLC+tKMKVSGbeBVpL7w6XzSJYpTT0T9nklQtmmf"
    "VNL6eT3ZpJQMm1VvNcVSYRfTgIYpw+l/+BG3xAe4/ldtBAG110hkzWhSzP/g0PIuZS1I+6y15/wPrCnOmEIAKBAL6r0+MgtM68sH"
    "NV05gnc/sR+RT7Kgrt68NnO52TTKcbg4WfLEC0fntZ7sCJCt5FrBvcm32SjPaY/uPGY6ni2u8r5o0zrjs0S8oqjLKq6TSrOx/RhM"
    "CP3KBzVtvzWLECbMuAUa/zqNwHatI7TqzcFN8ur514wynHqAH5cMS03rrm7dR402bbRk/mD0NGuHA4HpnZqNphOF7CQZsQMVZCb5"
    "HGTaj8tfZ4WtZ9iI4gdHw0scCTlqRPZ5h72NzAGUhCStAp9FoAagvfmxmDDgDwL3j+m8n1QYiGoAZTywgbkm5QPq/zWcEcNSGU7r"
    "z4lm7L8WVGJW6vdBxLSDyZ1sfMCglhGqfxyPsEN6kH8fMIGky6MSy41w51MWmaYd2ZuqhmCYqT3v9nV2NBc8/IR1BxBdnJn5fDmj"
    "Yx5da81q9LEXQQ1OUMO4K3j7uPHV09M6OyAQOpycfETWjQ2yujbuiK6kuiUbLfLCnBEynCFoZM7WTo5jWCS4vYZi+i1cM2Q1vq9r"
    "PWds5XIiTfGkQ8NWLEMUXERq0GbQ3Ft2ztbtmlq6N6rBw7InvIQ1Y6d2BnCu5eTkZHGybDS6DXMf8xXCJu+Sd5IHGAs/8mFXt0eT"
    "60e1m7x94RXHGq88gBOJp+vYAbWrhHc482qGbTUKIeW3Z1fjJVHISSxFChAVMGqTOgLfJhVJl9KmIcTBlCPw4MtGVLYkT0nx/EQv"
    "iY0j0HyilcDvkVBroCaNmva/hjAHz4Ir+saep8jpCVK8sFm6PknTftahfCdrHOEcDBxeeodoFeX+WSDGDGMmb4CheEv4QuYQJ8gw"
    "dplSsNfsyicpkmmgaNIZih+k70cHUCn3B+h9uxlSPkUX53TQ+2SvkU/Gl6Mq3J8HhK7EIpdZfPM3QDSWHIMk3Ht7KOjXZhwsCuH8"
    "ppE3wpAzWncn2sxHUiKAd8JSviLLUFRcydvcqG42s3gj/XHcZPJtB/SwlETLdXF0Rjc6IcWMXUAYIWaurwEFa3bPEZF6kdHGSTNz"
    "5BWT6KUFC7Pui/yNi+Ws/yRvvYm0rkfsiL10NAqR1LxLz1R9Wud2EQwy6YPoed2nTpHLX1rTleZlEpLOSXjGaTinw8RQgVBDy0jc"
    "4HDOyFjidU2NDRK7KZOcgcvA5+0w74Ju/7eVDPiNqk+wnRMYelRxR1WfWB/7J0qM5fmhOjUHM7exhmcFLMB6R4UFlQl8mzjFzYRc"
    "tJaLwdazLQhkcqvQx+ZTQkgijMxQbJ9yU+ElBgP6kbKkKV+k8q2xAQddukSqyCfqgjEXKz5XFQNesDlnOD2XBT7s3WRIL73gVyWJ"
    "YUEth3xgS5WlCcBWwevNHf1kAxrg4WSrGV70Ac9xHzt4D5yRUeidTDqHe2923u4gRR8lW6u47IFlLYCEKtV+p7//TX9/rb/Nf4mX"
    "XiBD1s9FwG+JRG8cJ1X2yrMTwj0OySNH3Vm0haYnzPEUHZ76mhgaUtYM70+T/8P6A6t6MS5uLGfoSDXKRoi4sTnhNmsXkGXxDGxw"
    "n9Pf+VneHPbQI0QqVgX3YOBq5jkzftOWlSi2puenEY0YTdYhpXyb43ND9WwqbTtYhuwBpDPhdt8kruY5ZdX+mDQU/PQLhgXMua+R"
    "p2b+iyKkTfqIdDfjmx7IQMKr/SBp1J9Wi/Q+S/kmcjAuJsL1P1r+Gzd/H+p27JA7ZI3AitN/ehmhWFvNEtlOpk2tvuC1Qt8l0QgB"
    "2ZgN016qcB0zFC30dVq8jOhKpbYhOeF9NBcBtyiu9LftwlIHYEzSfNnhCluht7ZyPDY70XSdCWddC3mdF1TlC9tXuJ6kk+GXeCUl"
    "SRt/3nLG/yZ53AhgdYGTFwCJA4g+ss08SqghbpZ0iH8jc4EVVSz7F9P90hHXmq0kIj9ozEMpRy2w+DyQIAclcszpHXPQ4oQrJ0vB"
    "qa5EjOsg0KflRhUSfZWonhaDob6+hjtvCRw31dJ1vYd7YzacQXtCqn3SUb7d2dV7w2bBbbnCopMSt+Xx53mC3JbLi9zk+6/2q7XU"
    "yGW2C1+pXDMj5Ratggreo/U2H1w7Yg+w6mNXuRxXfgvA1dyiQ7jlLN8xoXPFaaN3SYhqF4LIgcITp3nfSgZQ+/ZggUv7D4djvL01"
    "ncDJHOLm13z81XBEhiJNuI1Urup9HjK0gYrTf2597wvK0RUaooNpYm1kfI1+gHQ0oGuWjo6rP6pf01RvLCeVp9VrO3alIpDF/KuB"
    "AsJqGO+gdSAZDigb0joHJJJG6W83dsfSkAId849nAXUrxeDtdiTq1Nrg2kTWPaNCLJq7HYs8tYa5NlL9VojQiDBYzYVGgbgkzLut"
    "Vt16dtHdfvJUMLh+kX7sD/HWwgsmlfVoaxJQDeV27NaSxLjTGw1ZRHVM1kfABcmgBO6tO2d8If39D9MphXD/gLS8O/vJ4YsfKUf8"
    "OX+5dY7lGv76q0xEMkZztnmYP5JBdziCDUhOAKYDskzaU2YWW2wLbf0qrzDm/ioI01UjLhjCSR9nSq27n57M3UtZiuz658yMF23i"
    "kqy9LMHoLhQjdKBuTzDKPcjymB54lbwndf7KPE9p/pT6GGiWrTKmE/gpOQbpPEhz9JK/Q553Tv/RYaGg83bv6O0vnEZ7F8lt+d54"
    "vP1VLXnSaNCPbfrxiH48vqELhhJYd57vHO3+jROjN1zDvbNFZWb7d7RjYO0pozVTHZ6QhOPAUquZxBUfPLu8DPFqmFGeACQB/jG9"
    "kpGcUastP8O9zVkmGGIDBUj/k2uEEDtGOYNjmmdiXzEepTTs8Ws13YE6IPCGlIPYp4sJzer0Z/5gnJ1r0i56ZrwQSHz/2HOI9Igd"
    "h9DYt3sadQb33gaP1xSdH5IsI7v3Fd9LfMtRaNaEezHPKXlVR/0j7NO4L0/UR+kXOIabTcGMeTi6IubpP1U5unuR9i4TP3szjXNF"
    "b1IBBjF1hreVdD+dF9N6Fy6+slV4FJ8HEjsLvP10MgQR6faImCcVvIAiEK+6sIRlwC0B0MwJVNM0BMlhUmYnXQ8yUOQQPF57JQei"
    "T2Q8w7XKvx2T1Xvgu/ipYEVcwOolC7d7MYWmFUcGNS1wyqVfSfy9Ccprynlsshrwgkz0/fSsO193bbe/ugOO6EqRRlsNuFOqNwD6"
    "SrxF74Kw5B9dSreeaJ554vWgPkq657A41cpxg6ygyLmBHUFNj+H5xWLVVNeZGzOZ9AekOtC3WxAIuwN3LtBVqBxwvSwndp+sTcDO"
    "QlKYjKcmBX2oPxjYXmlnhehVrgmWmyos/zjzx61HjcbpjXk3f2/Xqp15OQPsRC90FxBhqdYNZb+pmoPJyIR7NJ1P0oWb2NDbg7qX"
    "3hJqzSxlV7zAIofrzYhjpEBjx4qi1iV/ltu6/vevv/5a+a5FfVa/OznJjJUMP7X5ipepPd7/X2Xv+JpIXTjHydBvrcpGfv6fh68P"
    "4upGyfYiUMBs2rsgQConJ9d1WPlu/huuOvTHadWBpkaND32s427iaOYAyK3q5+CjZpVmwbmkeMPuMkfm3atguTRJJQT8PCOy8m7J"
    "6wnJwnKNcU7LihIYvfuqq1JTliY50gvGLe/gPM0v1VzSLybTj2Uc6sReDcpsRN/rD8eBasEruOECh5hlKd+Sx4sbFrjomGEmGjMm"
    "RjiSGDk7mIb3qEC4JFkv2en3wzsUVC+4Q+96W7Kjq9DLtuxG8CxYcGJd/G9K22Ohvdb4HI6bL7DoxcynoJ2KF2jDfG5dcLuiK97W"
    "3/cVoqWksDvK3JSkFFIgDsQDlNgw/PvxMfRZFAVd4A9zOih9jLqUWnS73vBVUN0FXR9s7EJOK41P9RaGtIKhEaVgVnFvg0loY1Nq"
    "FjClcf8VK6ALe8pq35D75/xcCvc3hZ0s0eCKrFH/0J1TAZKKveo+zwSwGldKulIz1ef1xiAjumkAqckSlih9OZ1yNkIVm8qqZrIL"
    "D7AN5WmacttR8Ri7sktUYDCUMjTuBjvh9NMqGSv6XsE+zaVe0gWcES5zqU+y3OIvOOvX/5SpFLvIOTypIcTSGTHWA+LHFDPY6h2t"
    "OKYJgTMSt3vjFGXQ+s7ZgyQIr1ywG6ygNZ/ykBg/d4daevywg1JDpOmt7puRo0V1QrihVyf1Ba8GJYVGCDSUjmfq92F6zqLj+uA5"
    "RihTqcflmQrMQZfSlLeTYqbTAZxaKBkwk0qsJqRJAwdrobGVM/hiays6YBzHXtAi2n7C/HmmV9OAeuUZdwQq22WUQCnc5HpZ0XUC"
    "Y2v6qrsdFVMyRLAuJkNZRCRqmLIvDju52g251gHqydGcvp1dzLt0O8tVqgi86s4scblahcKqfoMqkXdA9eEXsGBMqfifn2DRzZTO"
    "Rg5W5FDaa+ojyHnN3UaciUidAEKqQxBWHZ8WYpA4fPRkQ+5xztlCigWJ96andGBZT2trNqCVKpFJrxYukoHHmEU8wLkURFuSCbBX"
    "RFsn9gYfOIt7bnFuk7DjhgRVT6vV4rxXjGMAXGMs2RN/BGOF0YHui7WYLc9QT5PYOzc+ldlyJW+ljLSLOU6jK5RvGkeKp9Vc+8Mq"
    "NCu2p5udIALb2Uo4hz4Zq+uP3EyePs3tDUh3JSusUkaqu7HLHGxF4OyQfDFfsnTZlq9q7nBt5+9qFM1tYJZ7nOxJ8jZQTnv+DnFw"
    "PrqOuuOzPgi6y2QKM0w1z3RXdKwKf9/O+WUb+QjtuP5RU369jfUIg+ecF+PGF63uxqDEb7wgqlnhYxn8rlgDjQvdZKSLvhsuleDG"
    "Exc3fNbXkz3JqYH2nyQaSgcxQ74IFGEVeFCGlV2jZ1d9UBocE5E4WKotJFq6HeWC9S9FwPB+jmJjLbyCdYPG4LY6anfq5sVyH0qQ"
    "YtlbMt+2/CrDh78Of80p+nTsVa7mFuwt58YU+0O1UtEPv5Jn461F9TPVVX75JSyr4RTyRSdNHfnwph9nrMOmKxUamKJOL/DkzM8n"
    "y728AiYkn/92iDB5BeHbbnaZB+XxdUzy1v4eoqc7iAV8R2VzaBCvbEpZTrOX21sTgnTEgY95MjM4M1x0Uf+sYhyNyCvBE82rhROG"
    "gi+gqcZ/g3/wgT89jbAb4iRipViYhdyRXJNQyBmeqRbtGNnkniEdnySe4774dfHaSVrWScbt7DTwTnWpwh5NzycJdrHb9q+akiFa"
    "AwlFw+ItrtpFZUY1fphXHdDbDqkgiTmhcaHUObeB5sU5wbyI7gG+PR1wmYZndUy9kzo2LmLkDawoIMxnQcYoScXNU6m21hFco8y+"
    "c2gnkWTd9YIXvOK5yfXGMUZpnf2FMyfSzwHV0W7O6cj6VZIWLIYXKyVhlegM8hHUZjgaW67PF53dTDockfP8eZ2+qaDrWtJFPtp2"
    "s8a1eoGNWViYh9891h5wJ9MpbbrqJqWxBPJDae3Y8TlPh2e/f4N4Vy4+zo9aTqgtibqL6YzWlewMpsAoMP0qnd850lyM07YTbWTK"
    "NFELCvA72j+C/unl3oEUFpYvueLwwZF+/cQpNyyacKp2L5iS3xq3RYjzdPEBJGG9WHCR70i9X1mZFmgBhyUm+lzK1chiJoePvGvj"
    "NIxcedzyJn8qDd5NuLXAakh2ngLI5Mko9OZ5KRkAQ7VOvmgnGzuyGnBN2uSAhiBaVA+xScuBgLNgV1Z0zo5FC3XnYJMg5gN99nXY"
    "Re3GCcAuRJ35SUjCzc8O0/n7oXXqjBTT6qM8mcG1QiGtPgXCoix9kGjnzil2XN6+f1Z3kvW4Gaq91GicRuU+koH5C0QObA6u2u+r"
    "flUKySZi4HXTk61IwVUtrF49KJjizzZYHR23mIbrD2fgIr9YBcjmgjKprSKl5uJH4QgZJeU0QP03mk7IcUZShAehsXddbwOam3PM"
    "pIYqrnCY4GTNnFtmEDdbl1kC5xaAgtO7A96y4hZ0cau7PCezddo3gicrRdnblXPUXlydzYd91fTiBVEWstcXX8vZBz69gN/2SdkW"
    "EGCaGouly1uApkAlRz4JY1jT52DIxJ0L5TfeXCWUZLj5mMuBjEFUa0SESQ8Etvpqi6rW652eiFm2Ku8+f7X9hIxqFLoHCXhKYQP1"
    "ZN9Lh0/ECOtykpvxNTGB+CqIjl3d883kq3mnPBzQcAh/NVLKZ5/uZxa6lo05MYrjZ6ZVskcjMdbbXCu75Mzo1scOk7F0M6JPtcRJ"
    "JRJxU7u98HXcq+y261yfF9Ld2CQwoWOlecXzNDStXVt3zeUN7+Lehkqene+R+v1F59Xe4eHOD3sshe1LLB/dfOR9D1ZnSEVoRBAk"
    "Lsg4MFlHZM2QqY4SP7ylLiGoHP5yeLT3qvMGmYHeHIn2m/4HtylGN9SenC8OTInhnf2ayKGCSlbviuG7C3OOkNX55S8idbLjDo/L"
    "EvJ8Bi0Z1vT9kAA6u+LnxLrI0VtKHGCznjynzUlhxLgiuQqKDlpUYhN6C7ixTMUj6PD1u7eowlqHTzCzDEvKIwLTEjpPLpGBCywI"
    "ObKjmwkRWawGf83vCqgYdhtuJlRrXtJ9KIjUdEmcF59MCeTDcYNMxO74vy1pZc5w6V+mVB2K/HrUlkTdzEHF3tOikIcgISlgoEN6"
    "fNhkDun4cPv0+BC5HE4mj/iEO5OB169lf7rq+SSwkgVyNhJC0wICXBfwAo43CVy04I6E2QL8wRIyGOheOmDP0gmjxQfaKEDYFe/U"
    "HF/yrSLHZAMAYHxsYTSP2f2b9Nb4JcDxY7ZMsDOi/bK74HbitUT5VPFGBiMnQwGEHYvnAUZ5Uk/eZbIN4j2bCVjWQkBjggFjtynC"
    "OWKLKdnI1nJmR6Z06dTzycZwIa42BIL8NcYNggXikCx0BPeiQyaECqtFV4NVJ5OncPqaE24o5MjOxIaY7IJ9wPN4V+zp2RKUDl8i"
    "pnJBFBjZ15OLdDTDHsjEXnXnlwg1mjjMeefw6PWbfyAL2iFzM0bClgZdEhbZlD3nXA5d5nDPUuDyGXh/nB2wvRrP2x9SiK8kzCBZ"
    "gedygUBv8gm8QIq/5ILCadkVdCIuyUQs1KBIRaxgGByTFybjHgQnkqIgmYJ8ZORL2J3IXtL6aFgrVIP0g/Fmzt/K7l0JJcIQ5GT5"
    "AcVl6fEHm/D6A70j6yNFaD9cTOm/MX4QctPVRIfuA8+MDiJTse4Z5RleUGQv5GdO89Dnwq1YlJkovc6H78k9kXaZ/lfnqBmSKqpl"
    "yan0rocahvzHlR/hcx4mjzLMS6ECvfNtJKVVmGerkDRLtN1Tq63OZbbF9BLOn7+ngf9aGJ1oY/tytRRcuOhGIHUPpYHobv3e2PpK"
    "UkCwTVAdczmg1qYicnDR1CFjianpRPeejbefdBjarIITN7/qMJBFpSHWJys+8xqh1WUzV9E3oaJPzlyV/ZdP4jpFE47ojFF11lHV"
    "E7+n8ynEl2ixZSNkshrC2LO9+RRFI+5avu6+P++Tn1HFRDf0RQvT16B2CxWpMVi5ZNUc/UHL8D/oQP8ycm+sD9dFZ1C38gaCq40x"
    "8DfocEUpQ1+7s3C6RU6EfiFtg4XTlcYGDlyuEMQzlsk6XDtvVOAxxNikUAVSC3W+GLD9FtxQoxotshBLvxN3fBn2B+yWtbgASp9X"
    "mlThYwKnh/7geEHlPmD24exQ7udgzIzqIVA/DxL6r3LZZH8memuAv/ARXzbR5xk+neED1uGhYIDblaAHylfRNnjn0iCOOUJy3Xbk"
    "IoUlYhDGoIUUI16jHTxaHtekaTmu6eeNmMn5CzaE56U5ctUDakPvTcBxrql3wHU+bHmsrIGtVCHhfYvIj3ZCESH3lcfWijY5+PxN"
    "WBcoWqOlVWThHf0Xt6IqWcWyLKyvl6hVMCQUEzczHeW5LGz2OL+ynCk9+F3RjOFprAtuN2YBQz8XzlQiMdzr+N55g2ifddcEdNwL"
    "Kuv0lBLpKKe1MsPPbR5k5X58BZe7Pevzq+5ZBMjnmWG7AjGWGMIWHtO9RoDmYZF+RMoaC21rDRo9REmB1KC0Xru8zJ6NsfMgK7YR"
    "a49pFKvxmMfacVagkkqPecydaRWr9+hF2fHmlhd+1Mi6HAVqZZaWtmPHW+U7oFULS8r73SN5sFoet1y0cHqfVO2Wb9XQR2Htck+u"
    "d8J01rkMvLvBdnV+dN0TmMPzOVPPp8pEgLo6Qy1N5Wk/S4oAGfV6jHg4aSXyB5cU0OWyfpYz5XWBjejYfuNQkWpORpSE+EBcfiCv"
    "3EqYBs6OiB8PbSMXHuBqB/oztWuxVYupl1f6x6WXK+AQfkl6W5v2KgB1qjW6nuuzO0yU+nKDgMb+9G7v7S+UCbVxeo809icayYmu"
    "EEoLr3GIC/SZvSohvPnE1tBZoazeKuVzK6+fVeTMvfQDJTz6WgU845cdHa8AJeJ+5Ggabi++q4s3AuQDOzv5qsR53OX/SHIhdpKm"
    "UsGc+tMFmZFreVeQvIgZ3aZmlx/wVmQKfl6g8rGeFvuIvGvX//JDgeeWZ3oWkTumERn3M6yOxQhNOKGKZxTeWY6hIhyy9D+kYtIt"
    "VsSRqoDC4DmER5JRRAz8DmIA/Ti7RwXiUo3kilpyG5Y4RYjm/dSYuufnlB23siWdw0bJZPfU811CyueYVyq8Qy5rnMfFwzXuvTTN"
    "Xc+E42fHXIit/7F6WvDFoAFtvq7COvjkvsTTghUTbbD+h9cE5000Tb6rsWjTGaCg2bI6vM4VwW3dCnylL1nWht6w4kVpc05ARU0l"
    "xUhZM/Z0vb1yMO9pWw6XOQlmzaNFpm/zktatuUfuQ/SJVjopcbk+Ww5H6loDJ7RCJfvg/o/4tNpITz+fWyFr8fF1r86Yc3MKoZYU"
    "g9dFIdTlniXpBNUcRHJPKfhIUmVwi3qM3i3O5ZypTPW4lRJv33LrdB5OWfAhdzzIj7dsIh6E5f1tH+qst790jt69PThMWqdlwRVu"
    "eCbiIQ9PTvpfICQyj9Ic+17e7IJ+bJzPT0ucz/2XAmIhs3ES80hfLbdfGt120GJwbxzU/cxaJNmTSFKVGz057m7xRHPySySEKg75"
    "FQOhWVijm8ff4DWc2f1b2/rRt+KzoMoXjYhbujx2zcFyKj6V/c7Enutz4GV+41DNVf8Aox56w+RIWdQJ7IjtoGthzG3Karsx89rM"
    "cvubc29ZdcFYzQPW2MPlHKembiEXJcnMnv76a4/8UeCQPBh1yd8nAKuMjS31JPC91j4lztNc+VTZ0vc4sEvTtn8W05t9lnxvjDmZ"
    "pPoG96Z6frY8DJZzMjRQyu00lUwtXE15uszyEfgKN8Jf3fUyl5YdPgwgJP4JLRCT6DGXg3B6jCRwHi+hw3WYv2PTrM3F6Y/7RXJs"
    "ID31mBcjnFoNhJVW/TqX/lC3SXi21zvkQThiu4x4GVhrH0ASf0XeC2GXxRp8lULj9U5yCrM7AzUEftp0s/G0CHo0DrX/GWgFDJVs"
    "TILbq3Vcjlznx6dltd7yYIJiKitimcSo16I7jZfYv3/tWlVvzHVa6ALy2OERSicgIsxsY0ljSxdEbyWWS8fEC1vWe03koJbnseA8"
    "GYjrJdmv1EyZC5BlcTn5StQ0qqAdt/XbsJS28f2N3NNVPwAGYksUOqZHlHeHuLGJyP6TojGK7tgKXbJVvWVlVlj1/F5QrChe9z3p"
    "L47VNLh4jlR6kcqiDJ+UbuJ6W8ISHeMoV5mn4ceFt4xCtK2Fr49bTxuhNG6oenlZUUPRTXXT3J+JCjGRuWY68n1bD7lAU8IPcOuJ"
    "gAWdH9NiMTGz05XETROZnIiDTo0uhOyi1533pUQMErH9/ruTa/ROXq9387iRkkkmNkZbkB/HKwnDX+2Rc3f3mcOjdy9+KXivrHZe"
    "oVuY1jx3XMEtQdZ59lhxnFXAH4OHhxMYlTsZDQNnleSAXFPIJZeApdJBmTrAzG1uaMdfAmMEDhTUDrurngRa50lcMtiGdpGaQM8a"
    "u0vACM934ejKuCQMhcuax/wKDt+9erUD7veVSYZl/Ap4OOIogWI8sqDWlaW1EAHhM08aIWn1Qj9FGlJWJkFFafqjRU2nkV7h0mLP"
    "2O2HqIvTg9RlUFjeuLm3ZJISt2St/N+bI1Gx2GhEeI+1VPMun1anplXQySGsl4V++MBpJIpteeq+/xMO4k862lpwTDmw203Ra/yo"
    "53Pcsh0PTlELWjpQgJ5GLx/VDOLCeI8poeWOVRcCvnaF7pUKv8xs1zjhRl7gK9eYkwe2HH72w/6ZU7G8PQz5dteKJ2fjP6dWfBUn"
    "GOL9FQp2LiNP0awLn00ie+Q2NmJWkIPpz5ZwJltY5t0y7vo+rsn5ctKjI/ydYchdZrxM7Z6L8bgVvkdSjzRI9Mge3aoEM7mCdCA8"
    "dd5YgH6Tld64JazSxedeEPLWt85iO5p/hHJoQmAEdtC96SjkoHi070BTz/24NnGoZNhKIYWqyDnB1fH5yj0Y2DVyBGEoJD+hvBGq"
    "YVJOKHIYhp+2VNbxYqxtNl2jexM+fsguThj81A3oy1eMwlKckgbxFNioxzkX9+jcKhAsoe/AHejCSHTWPgI+xUvcD66yDdlCGGHw"
    "lb3jTdPJ5ukNxI52wcCaQxYM6Uk7qDsmnpzH4hqAjukPdHqaiIdAT8PoRStXjaVe9UDVTr9IXLTyfBLilQWcc+HEo3C2qI6QuEqR"
    "0tVcKmyCBvxippYdruhf8WAStR1MJYWNo9GVMYM8SfjWvE4ynwIRr9qqzmKc7lCdSb2Mh588sumGICjNdGiGR+Y4crglvmfn+S5S"
    "Uzn0hg6Y8teULE4ybssX0POYynGcUFG6OZa00AbCU36h4nbTpm44zyX30uRCDLTodL9Xi2RNO66ze0alMHbVKF2/X/7++xXboMj+"
    "1OI8hlg4lpw4Zg5BitA/kLCvfqksXkqGMyhJkLYOsguoNtwtaQ7n8AmSvi+Gouh3VvvWrfF2hqY/ovrWWMLH1jfO2S/nCTWkLump"
    "2UVyo4xsrqSx1KFOvYNEIGORzOD0UVfeq619L5czixiGSyCx4+qIhY5Sx6DQFSjA479Mz+SKSL6+KeZzxBNhZkOL7OZh9m6Qji0l"
    "UZZiIqKHt0oH8sly+lXdgMj8CDw72nu7v/OSFRA61k0kx2JcuA/E+YjksypNhVPtWyTJ301Yjj9pCq/No7xVVojMmJRjmmUzFykC"
    "u2K+DkV1jLBGIsZ0VQRS+SKpEEtmPavpaD/eemr96HEOpoOYmFaWgLPXnWERWIglJ2eSPmbL+UzyjvYxjczImuSuj7iB7spsdBHT"
    "6h1makQrVJ2AG/OWk2nCzD4+Od9/HF7lXXGeiU/ZyI882UyDbx6SjokUCEanylk49ank/RykH/J1zj3asxqvVMlYOLvZhdFKy05u"
    "Ipa9N1pSpPqmGcEEEKhuMSPpmWRrkYZrmq6KYFojr5Eoq/hcOItvkdlD+FxIjWB8DLVX7SZJsJLon9b32VZzO0Qg9f4PI1+sMoHc"
    "+PON1JAB4nqKOXJPNjjNL++TNqSjQZv7YZpvFIk5I1GHE/0kr9tE/fTFCkTB5Xkf8c2kRLX9VH36GXieF6gtOdY7E0TuYY0icWY3"
    "kGCzPBxmGNnrMq3mJ+yponDHKA+itAwm/2EvkiomTs64taSTpb9K8prdetQHuY5Dw1iYi9m89nqlOpYUfGGrWXrKIoek0fnlAEJY"
    "/ifnS2Lk48cQhTBTuPNOqAxRd6JhMUI1zKnEwtE1LsE5okvasr06moMa5yOjuKt+l1ivLhyIrsqoK/OTSYZ0HhSUQXJzakOFzOTV"
    "u8ZXiFmllgbW3D/N3e8Tog5EZ/do64lgdK55onOU9i5QrYsDPQWTSnZCvIJcwslMb2zYcL9Kdub7qVA7u0pL3qrNzz77LNnVr1gI"
    "NMRerSMc4VKGA8DuLSqhcqe97sf2W7K6y37eLz3OtdPRU8uFLoy2p9ko9wlYYenZ5Whwgp9DBa+5zxtXLy75YMDqEl8Q229YBmiX"
    "9niH8IqkVhdkrUWoZwYr/BCIlRsilUKClk4k9q3LWz1kZ/oeZPjuwoT1Ib5g65HH4ci7nHEQ2PBeg+uKwwaXD6uha87uiwWAmZoa"
    "39EUQdVfShIo0kqXWbrW5Vnd+BDECsRsU5wqybCvrg51FTPrZY/+YAriib6Ct5B0ZcfijeGUNpBCK4Qqqs6gLxyFEW9+pKwpoJDM"
    "QB+iaQhVc+cMNOS8cDzQ2sEqv2nxBHpXp2KwxRbyrcZrUHaLrwrq3PYieWcK9sXApOVw3FByaFrJb7UkHwPS+E3Ef5g13msnseoP"
    "Tfp3NYkhF30m5QLswYxnryo6l1Db4xaf61OXuJCt63ay8qSWXwNXubgzTvvD5VjlnXuiOWMMMQQR3epdTJHlw4lSBVd2nUNx40Ck"
    "cZaUozaPdCVCFWHaBrdSL0uQxkt0yJGgBsjHGBTPJj0Ttm0sDjVRuzC3OYgMK1Gbw8xYIurJpm+T2JTRuKDsjExnZkhmLbVfcQ/l"
    "AdGBcyttRobUy5cv6ObWtiOnUMzocOFAA4aYi1H5Ac02RFzVmDqySC5GSfWX00Oyt3wqHbS49Em0MMfE/4H00GweQKceprYZgz9l"
    "/X/eq7Z2lsl/6TQ6u99MXOg2+US7WlH6/PQOMYqkiI/qu2vh/P1TlK9Ckaqzg3JUzbZiwc2Wl3shX8d9bsO7oayVXemWJSVlTc1U"
    "bTlCzKi0sUMcqGmwat7TEHEifd6sqrCikcBqFb2H243uJGfp17vhbPv8liOXkeXwoVHGBt4ipqDCO0oKAoZwwtlo6TSEDhDWS0A7"
    "ZHc9t7NXXbZwcd6GCcXBW4fGn/59J7HcaMyt8dMSyVwsxiPnY2Yn0yVfDdsd+cvclraF29zVkSR/k1NemTfc9FxuI2gmTRMbRlsr"
    "hvXqK8thndOXmFeY2amZAokdUVAfvvvhB3EtO8wtFdhWo6zN1XnMy+vtmdnLzfG3+IdxQuFXfPlA4sQ5eDQXEb4LX85vhv7UH4aU"
    "QeAfYIth+gQ7N7/r5AeYU46jua4CJDz53XLYqTD3kx450zI8CWqMVd+yYxXdWDGiMBE5N+RTXLwMQYfe4wOpB+Rtes+4X4mRgNKk"
    "9C6GMxM6T3FsTl1WGYX68KCiiPOi+3wWREJYmNS66hMZ6kV1IgRGGKuDryj+FD6Jg9D2S+Ba2/HmNzClTyT9MOzE2WSLnp9sfHuy"
    "7D971MfPXu9xck3nq45MGZTakbq8+eYhvfftZtXP8AeE0zXVhWQrMS+e2oZtTAIzcobxgfLS+C4TTP3hexek8ZL7+vaah8HYeP7t"
    "NafnkGr1NCWoxBDjO8m6AxwJ0pB0CGg3gSTzaRgJxL5LOIal/fsQCmsqkkfRsL7xsXT/CvCebDx4cHydHW+yOyCbx69j2+uY5c3m"
    "ikG9Wr158KBgpMcYZHmgyz7zzOXWAJ7hKOlFD/8/zbbnB90Xo9d9R/iCjdw5V2ZTyW3V8VelDLanmiLAiga6u4dd2tlensbJbLBL"
    "CQFiVfPtRVPtqZ1YjxERuwoFiHFVOrmd1TM249GgYebe6151d3JvXqYdA2Dlt+gUscZIGkZmhg6T2DqdCsoS6/qbh7SpslZeg9ja"
    "GydoiSJgikYRBJLrZBWJ0xydXNBVcyuaryIJBw2iq5UbEJ+xbl4Og1u0F4pB0iXpTPmV0XI8QTApKl02ARgVICX1Jo7U8Jzt5TiS"
    "vZSTr7kISz3lR6JwgpkN2OL99WhLt4fybN2FnOjbzq8xG+rEC3XfyX4kliJElBCTAbTZJXUbIc0QiwFYWkbCfahZAoFI6axFLT4M"
    "+4sLAhfMAxhtnxo4h/IDWeIq5NZIHfjO7OBkGPnV7/m7wqE24RQL+I4vFpTUXkDk1zi5jpb3nQ/VVZJMMhSvx4pD8pRadK6dLb+J"
    "w8niI7Ja8ksrUCUyv3kKXxs/Wvps+tGgh8Eo5G9CvrL2k8cNsh4xdrEbWTUoZoxX46JfyTZqCz4QpSBaRDvZ+IzU3Tvk8D+5wlZA"
    "xyFJnq4k7ZTyNuWzNSTWEBVxq3UDcLgnE4ygSlC607q5epT9oyQRcyT3chCCnPn+Ig7jVraRCqpiDKXWyw9QM7nObhw0yZbn5z6C"
    "dK6H3AA0Dvxs77IdkEYQAAS7titZrVq9WxDxok6p37B0Gr3RNWokNYE8eKDcwIMHIgjkcWWExwvO2ZafzXxW/a7Scj9yFVTPocuR"
    "wkAmAmc1bpUE5ZTV9AqGXRWX5xFfOqmm1pQXloe0m1gDM+EUP/v9plamiYNmHeuW219uPys/8e7RCIIO4y/cEom4Ah8DNp16saet"
    "bDQfj8vbqNtrjg79hBgLwh7mcUpjlnOfUzkLxB+hyE7neny8Oexvnt7c+mZ+SGLM1S0vyznqn3lXf83HoEI06Io+vSNAF0NfqTCh"
    "FmfvLjgXMCXM2bIILURa2e2ngm1EZA1qhUe4cFILS2fuJQtMeC8F7aEpJm0GJ7zhoYPn1hG4vY0U5/EkMM45lPVgK1zIw02p2nzI"
    "yUXqgAW6mqiTZCQizojdle6wut47Ht9X4PLzvBqHGvu2UJ8JUnP7JNULd/OJ5/bTZvNkOUgbg8INZMAqhL2SQLxW9LCPtDdFUnt6"
    "670fJYx5BasSqljChFkyZzavutZgDm3zRiwnq6ajbMYWeN4kSmZia6nZaBxJnzu5pLOih6yMTscTvPhBejUniM0qiZi4AO3qGgnt"
    "0ZmcxOju+gJHCVG+SyIYZwM4S3RFK7lXPTTsNkrQcNVJ0XxZZqu8ieVIEtnt1S/6G+4vrOvu6bC9qtQ0lcI9Jal81yI3pYm4VNgw"
    "VmTTHp5LXaQxVMnnkm2YsMIpzv2p+s1VCs1oKNw6ms7lMLHdX43SbLW6kTJEaRFa+TA2EXkUSnOw88pUrnjWcFUUjICVUBR28xKu"
    "Esed9ygvS/7JLUuRZ+7nBPxetYNgAHOaST1D2j7/VVPDet4hAJZnqNfA8mcg4TgHg7Q5cieTeqbkTj6AjskdAqaGXnoBj7uUiA8n"
    "wHk+nLLPTLPR5IQR9ip011Z4/JONSfqhMznriJ4wek2KhEmT1Gl0rLSJozlonCVqbHbBKkqet0rEOv0K/47HTgQ3ISepjFL0VK0h"
    "atxgFQPYEed8jdOibFUinhi88ws7SH0G9BMTdHzJV3HLYpw5wCXqtZZaSePY5igciT5+9ZXQx8SaVEzv/gp7yApqOmflYc5l5Txt"
    "KX7yJhG6RPEUylh+4GIBlwSyOQlx61t1dBwpi9tchnnMwktvaypbHMgr9u/VaOaimr5RLisZlDugfsvqv6wpDAPTdH8KlUBs/iQL"
    "UpmCoKjr1AoyjCXSPys8uThE79r0d8Of+/VVio6IWgffQu827OfxRmr5HQznYyNqpL1L8HIFohbTfombEPw4yU8+98sGCybsUVx4"
    "M3KEDNvBpULULYLlK0idQ95UaCTmUU6ZQuoiuSeK6MARnLRKlVKYQqz1q49EsSDYIUOpIiWK4+gg0+nni25wwcKmkX9lOBEldN1h"
    "TuJCMsY3PiqJgAGVemiGD6hUV9A5sw/NpssASf4/btZvk7O5eiCEkWw6WjtRxDgvKCOIV5CFyU3oJgJIa1UwO4PogTk5lD/ElfJ+"
    "CF9KTrHrS05fNp54y5SOAhiUK4kBYVRgnKWjy8Pz3WWj8IeU/IRfF5+oCkuEZLqoRrVf/WajsGcBlsP1F9tgu8WYd1Fgx6Rl853u"
    "bEnR7BB9VmULdOXaYozWgPSrofxaKjiYBV3NaQlhegPBmfyggwErl6lE6o3TMQm+0b2pRvVDhjGCLEG5C6NthDMzq0gRIwxhoe3q"
    "fX2n+Q/Ld1TcyGU5SiIMorsc7C9WMuhkvY0uKM1/SClVD5cjom7J7jfMOKqufj6dnsP3G74kDzEqntYDpW4ehWzFCXes3EOL47aJ"
    "weKi1uiJUk3Ly7XkgQb07/x9Z//lznPUkKOMFS8PvUrXvB5EZ2NXmWKKFgivRf3EInfWyYZ6iZgXKQaV2SfcgWA6kSCEHSS0Tikb"
    "6gXVRLxCLpDovMWcNpphgH0OSuUCwcOM2JO8YhPhL+sfmDojMoRu3ymFzJDWqF52XXqb95JMOA9RGOGSo3YQt4dTuI2tBIlcolof"
    "yh9yVZoqfd/8ahvJFYSKm89H9JZvd42YSOOx16b41kSDhhIVuBnDTeE7+tokjrIXHmRBJNMU+uRlQjctXDOp/c5WBhT/7cmZuZAl"
    "zdAZbZBtXIjgLxwocc1wJVKnYKB5Tx00fK1f3im+1xBdAsqJyw2ZA33Fnh6rlFJ9hLe/VjUmUn2ddRVsTCX3lFstrB6G/EIYhuvb"
    "1mr6d019k3NTzqsRUTzkNx3L3YMHhrPNAu8Hw8Cbx60VBOhg6mw7pxJT0ZYz8XKOLPDLfFuSOjsNGKLI3rdCsxOcOrSiVW6ReJRc"
    "A4Msq7VRFHbPJBVqh53vgGaxvMrc9RfcNw7EstE4+zKRju2bkd5XmVC4y5L7CaOAiT1bTDo8RLlBJNQE2PnIeWnbtBTGeAAea0oF"
    "Vq6i3RX56mIbx+7CKB9pItaVHI5adVUaN+cUlqeUtiQFuiUKPQImRBCidPrFi9H4BhQ4mKgmIdcfuIfIY8XNlEzYggycKynVbdJT"
    "UromgpZWbpNUkEYhXJNkhtBLCbEd0zGxJu5/KSWltCmtpGeqb2ixdH3eIU+rO/lz3uaduUo3ShPd3xXHSxhTZv2BpKpyyMUT8VvC"
    "PD4Wnj3TGmMfF+Gj3uOTjRtHSNMifHOWvaKVWfOg1J6tEBThBRforotAEdIqSacdbV+w4dkKO3nRGAtG4GagXdx4RYNJN0+7kX26"
    "1xS/Lt5RoWhKWxUxj2h2FyqWUjNlQJB6AZMJ7k+sxzKjVdByLiTDXZOjPo9ZveGxK7AUqEHHEV752hRMp04Cz0GukcadIB+Kk3Lq"
    "+/2Xe4edN3tvO+/evHy98+K0VUJD+LrBoNvwJayLjiekKXErkgaNcIUk5kZjvD0QEW3c01KRUaRiZlypRsoNcxClKmyhVoRXC6TM"
    "+mX0Giofql5D1RhuqRNVYRABzznqQOWkZVKzyyE8WldowOLxDExw88o6lM4Z1WGDOkDhJCMjMKrRTd4sVUeaMVYvyqTcHyJfrvJW"
    "q9eRaukJpHwAIqVwonHBOQgIjBtrZkYtnsSJdCmulSrB0mdf7K7WS8GN1/zx6Hm5IVLPdHzBDX6xepewy1gp40Pu8S/2lpDhSI5b"
    "TiQtdkrOXXNKvEtDciaXCadt7M0xiBTWnM3+KIAU/ceVCiW6jE+l0euZ089bCDdcQOiTAqE/pq6b5PeHmpAECZ47viWfzSlFYlMl"
    "db+uuRA65G5bQaRc2hY9u69NclooUuG2cL2iLyGpmRR0tLWvvHLr3eCYxPWgO4zI19z4RrXNoNR5T58hvR6uOkm4qVcWV7xEIcpz"
    "k82F1RJR2+PxrXfjqbO9MaXqH/MWdjIROo7CxTziBTlaXEPy3IJWgLYJlSFt1lhPb1k+X45mv6BchLat/oirsSv7re0e3O8ah5fb"
    "PYQdfGEEY8aH62GZzS86S/VtPeOk8ubF97UEJcl+riVHPx8VNYEsFB2n9ZEozBB7QOo4uutTiSXhFIVGGfXy5et/IFUy8kruHRyy"
    "b2eYdFqyk3VMeK8wSWJuLuqaSlm/UAZixdGA3LlI7F3nIJLKDp73dPWHzTuH+/8Fddrzm+TVc5NYp9QKI1zaCvWm3E1ffvWEk3J5"
    "XJY9vZ9ohxa5yeE06ZwFXngy1knROSviahxqGAySuKnK7amghWanb1PmeSxZuUUNIeoS43Ue8Q625bIkCqBMX1IeFaNOYwZGTW9W"
    "uTb1TbG+kldzfS97SzKKgb22uGhYzAG5N3vbQRABwuSb9Ud3CCOQWAdhYJEJrQ8Ni6lVR7ks+Q+jKFEfRjJRmzZEkyM5KG2vX3jd"
    "sjF787RVu0kkAal2TM+l+o3RwJhyJRtRn4a+LRLF2cEjuGkGp6z+MobPe4Udi4t5MxaWS/bY3A80apx1mMFrlktZWdmX+COuDkgB"
    "SJuunLkJJLnue4lDSxk38RCIEKrQ+3beI2VOh/pd7XzLRIvW6PbaO8ZKLDYMx2yM/zsDBS9tuwbi7S+bTxzbLooFBC/XjPr9rShG"
    "5GSt4Lut8mqEDJO4sy7bDpitogCurNo13EZoGW+qUatQUd/s9Fpi9DFUa2CBf/Ag2Ff44mtqMUeMigeqwLAQhAVtxyXDq3x9ZdjA"
    "dk7aTG+BP5HG+yZ2K6D1S2zrK22ezmKW2jrLuU+ZZt8w6cHRuYM3RkxadGKDKDXCyI0C4i8KCLv26v2hpSiDm3StQpdiWKl3ia1t"
    "4GxW0dcp5kLQe9xEuV3VV9rTGPNFI67v2g7QYsrsJlT2LrAghj8v3+rZClWdSovMZkgepmqDtQdIS9zm7+iE2m1S9WohUqvAZnDG"
    "K62/6Wg5+e2KgFQNlcBmRQ3DYHTBsp+uJhi3Wkr6Xcvk9q0conK6aETFrGzMk0T9JJDpX0wNfPfyDieT/2CqCPTsmGWoUEBvR/25"
    "bdAaKysNEEg7vbjIA0YNLH757BduY0fs4608q6x4Mx9HGW55pUMdVarVTwBcVqai1n0nFeson4W7UD487hPTR9v6+nI3bf4ZzNK6"
    "AXlJ861ES0m4AyFVigY5DkXVOhmR2XcA4jgS3bC1hjUscNKCp+wVKwdyfk4ufmfdAl+kIefrLCaR5jFzZyK3sxLbbsElZr0RrKuQ"
    "t8SyIsgQNWQls6sid5wAfBX+kBIn+T4GNuQ/ALkVuDr4s8l78JdOrQC+C4IhMqu6CdBgWCkgmG/r56XpxJ3HlImOLmluDfd13eYc"
    "Kdr7Luk2I3gxsqFshFxj48T2xKvV00SpKISH2KiDQlcTEU7KHa7KMdeTgU8rEk2lZFf0iS+rt41fRz0o9xBNhe36VsV9WYzXk6Kb"
    "5MH+1U+E/SuJiuxC8msdrnG/Sg5WSvdiCbj6ztWiyV4pbwJ7WtFAnGYMzKbj6gdG06TC1FCKAgtddH1rlmkY3HX0EFVKMeSZzDmF"
    "JShlHmEs2dCyJZIPEDdvmZhbE58LUggDOAJNGhnCKh2vl1HAsbadbHTEYChppAxHJH3bbqsOlWWKz++kRb9M4mb8V2OkQR38vJFb"
    "QXL690QZ2M/RMLlFhchiiu2u6ECrnCfj1pZrt3PHebPmWjZaDmrTA1WQt6yz9g3TZp20Ol9WDVBO7I54oEWqYalR3KmGlacOrJlC"
    "VxLTDRZoilSm4rX8/2FiIjWZl+UocsqK2eJdbkmompPpvxYryXOX7EX3UYYAR185VxMYpKWBbsuIUpKVI1rCk3iaU/9yWx3j+afH"
    "dxauSlvTRsUK+exbMSNxgWW1hbwJHLkOeUaqUN0/XWy03vGQfvJlWAl1oQISZlBe6MmpPWTaRyxGRB7Eu+IXL1QTgshoynWapri/"
    "5umM/NsmdHrpguCcxZoga8xG06VnojKSZsQttRcRON2KST6PZefMPbpRc5I2yGhzKFFdPMLIgEItvAhdw8Pa5F5E9u0N5aiJftCk"
    "ktDIcyeborfud7qs+Hx3tGtUllL2GerjTcm6JJIw4w1DwYrXTTcmdvPGT8nDIfWEh7ceSTYFuUU1JovobXuXtELaz6q8QoclCYXu"
    "hTiZ6ne6FvKpgzW493xChexBXGgjVGxwprYPbHbGpnHt0O+smsMj9YG6w3vGao9ynwGblWTMzHmJQkRS57spPbzyIHkBQCcdgr4S"
    "hrSZzOfYRJNtXXNlwgJSjL58yenoOOTLfYVrYYMnoAy6Xn3BJFkn7wRmy/BFpmun50ctUQB6Ys7imhrSmjseksOuygs0DIQb0fhU"
    "eouPSavtXpWB1cy7KEKVm0+/SLZcfIyH4ZvoeZPmmP2sPDw6pu0+NZWNblZF0JdHzwu30nY4k4r1BoulPiEMIwSxFWhqXvHKVfl4"
    "tPq7lA7KS+LYJaG+yyLuRx52ezUw1xzQKUmSZ8iPj1UasVjotFATI7+TCZlj8ZB3zB3wB/IGrJiIyVMXwSeUmquwN2ZQPUNsh953"
    "ueGwWmp44AtMhIsO3Zb+PSMnkan6NY0ulg65fK5NAr9WIkvq3M0tOT83a8ducnJl8c+gHPyLO4Hks3vMWpQ4/+MS5DQX55ZFgP07"
    "D5wSqhrLPRvJ6SiJuj4zTAavikRQSuMYy1PqYqK5xx49a5RHPrujF7ijQvVBsV7jv0e+veuRfR4JMaW8REd5SiKXGtN3HZ1ruZGm"
    "cJ8E2Yeol1pZViGdlDrNnNaSVbM009iu04KwU5N7+Zw1vtRg2fq4zwGy4EbaKzoUdwqOPaYpC24Znkb6KCU6Y/iatKWnh2aLguXr"
    "j25fPCfa5lE8/lcjf8O+03U6b3kJRkyuQOeY6eKEZsfQD+xeOMdcRaHM46DXIfMjA5Fzg4By0TUMNHl85H5kvi5WLOcDMi59lLUQ"
    "hqHEEQ5vnGoFVxw4kPqK1HvleqtR5TkrZFF55QuBqVotd7EDFIPRcOaCcZqXpLWigzbzZrxqZmGfq6fG8nvpRIylJQfG7sdfwr6z"
    "F4ry76OhGEcPONkgCam2lgmcbbbJ4aZh0X2gMUQlXHcsdL7HsvrAsqIu7t2RK8Xo/zOYUocndWb7SQyoKQ/jM6B1p2KRBY935l+W"
    "p7qV2cH+ephBtwAXY6Yvqjc+3twmN7nVA0xxnlaiStm/hlPy53MXJsmtCkUOgqUMkUGO2L2q4576VbjzBTWxq5SHlShwlFoFRN25"
    "4BpVvRKIaFsNCIdMlBlAQzrq9OYmeuXSVm2tp4OhbTGdFRwd2YNqRvawmVc5+xK6Oc6rBkmpDQMoM+ho/pOT0U9fyJP8OVquPNY0"
    "VwwWvCgZ/ut8yMKAJBFg1t9u3tbLFk2LspTT7xvrTEh79kXSvEECimveAs1ffnt/wmt96yVfZ1FPezD+nHlHccdObZAvDNzuz+eU"
    "OKOiwFVt7fVPYYe3n/Qa7KDjE3/yYlmDB86TsTB2U5hWOVusjI9hil0mrJZsNWt+BXnf788who3HqCFGOe5dYBnPOTT2doALl+BK"
    "eKnnKLwWSod9PaAzQSt69tSHj8JT77yY37bzQ/+pi+quaWm2lx3EEhjKGQTCwQ275yc8VrLerN6WUx95i+tcdd6cbvFeTLhy0vGm"
    "1ok69f2qxn3RI3pV5Lm7n+L9ScudVhL0eRv0PtMflw455RUFWiyKYiJtakRKjN1sdxELkRzGu5fH/ep9iiJkIbUJ9oe/a5KvlWx5"
    "jOt33iU+LmD+c5N+PhBZaBaBwDO5p/EcpwLedClcNaFsktVVnjVkWTed2y5Num31o/Rn8ZeICxFPfOO3a0QJEHArSvzkFgGjtP9P"
    "WJZQNGWwV0kRTtW5NlFc18Twwj5jCxQ0+d3sSrSsplQe/U2adlFhUFRhu+kPTgOsK8Fsf/nkUS67MLLeUWrhIf+nyC1UFJzEFr9A"
    "1KeJLm41t0B84ZqIvuDi1j/8nyzEGBQx4otdherNlk027VVZ1DfuJNI4dfZa+UL/daKNwHwnoYZRaqU44yJMTKRxJn2agyw+1i6P"
    "oVTbEOcV8kg5FfdlkvvQPMtDrerILMXO890Xe99bVRK7M7fDjAIFJfXjRyuU1Mpi/OazGDkO3s4hsWgBrua3kKvZKNY7pGn8duyU"
    "2DsNK0NxgVFe/zkqRk/j1cl/ssdCRo8eBjYiyx2qdQ9B8WK57l3DsobP/BPOwW16o6XHkvfg+J+nNNEp/Y4OKZcHX56l+W+iV3Uk"
    "PYLhoi2y1UpS7XTeo4Tl2RAeXVccZD0adWdZ2l8n75vpOlp8kSsb6n4FdQ5Po0EjZvPa5uUySst4G49LD9IqclQ69/VvjGBufVUR"
    "QFY7Ad5CnSlnWSrcOjyHXPlb56KOryKGAxjyUsAjfLA4IS2LEV/FJK+rUibsT8yCV64FqpsqVc2W70yFLBw3O6w8EoQEouZfqHyy"
    "Ko0C4XRsNcvfcJb5cW9VQgXfIS2CYKbqHh3y5biyktAGx6Tq5lEK+WT/6qzG04kNjKaH4/b1rxsuYxxcvUF+A5/DazxJDnlqOpvs"
    "k1g8zU7s3iGrRS/nLVdSphvWOpz7yD7jE8yVhCrNRiN5oIfvYRIs17oRv/w6RfzSbwis/JkVS8H6ER73Fjef3yXk11ELrQNmTLHS"
    "pKQD3cuc8b5lD+bc+q57wJJguAVJEQPvTeYVyT1PCB6z+kSzN7hCqfioAR9ClzVFnT5z8nlcq/lCdAS+LOK9UsYvOT1WKRmGiUBB"
    "zmhQ2anJrZ5ILn2lG6bPYsxBQdTiNPImtf1djyAnro7MLMLx+LK8M6tTuTpoOuUJjiPHkmfdFjLmTLlte9Na1+I9y+6K2qZanpud"
    "J8Npz4OkWPqqm6U9TI3h+rCE7mxHYt5387I7Rn8l9WmuqXbTtDe3GxG3fJvPkseBK2xXXD2Ko+TcfGwc5W+3txvryUK+3x1JrqlE"
    "nywupkv0pGJrUnmlBBA31GzGWTWqxchJsjxvr45NJtGPWjTLCiEYRR1yvpOibt245GBJOSCXxtmOj5OH8K7qio4XYGitk+FLN6OM"
    "wRPSYoLMdS9Vmxt1hV233Jt2vLaLbaAMsDEH5aqAghpgvWoPt1EJP6nqisBuOQiSnDsevh0LgSaOlTf5jsSrCFZRypeojbZdfIlB"
    "LqThcTKmZiuEeumNs5jIAeQ7YSqVVN2yrRICY6NkcNjnabkmgHNmmpSZWWtFVPfA89DZVqej64knl6+Qeieritr5rOY7xv8+dy5n"
    "wfFpLx7jFUpTd5+bAS860CnsYWud+4122lxwdw3Tvw1tJr7iZN0A/e11naS42MEngq5YKv5SlcmKvAxlOS48tqXtzHbNhAZ/9OwL"
    "6Guc/ntjLznU50+tL1xWl+bek3aR99Dgq0eJBNutL3wsyMoIe/MC5ofFY2VPumfIIBQa1DSGgvfLc1jaNQYvawb4SYWQKMk5EGvc"
    "acjSLcKkO0GgRiSxVEmNNeluO+yu4Dt21x4fhT06hqW79vW4FclSnAPm3zM2tpKziruxlbtLlJsbJ7uHh6Q1GYGp45ApsC+4TUZL"
    "5HnqXVGoFaIqrjhRJN0VZ/AuBoqC8+O7Js9C78ZalodNYjATMIKW3zBU354gdcpo2rvcspidXON89alU2xa8vVvJo/o20h1/bb8E"
    "FAC9lTT5W/DOW0zo8MXTRmP28esEWUKOyRt2i3Tswz5TQC0DR4zxbeNJv5zEt44zw7nY0UZzG7QGoxRjcFKsLRJls5Ykxfo6Oe/O"
    "WvUnTxSsOVIlGFjrj02f1CPKhiHPm5Dn1qPHBLJw5vpBTvYW6XORpLbJc7p99H9iR4eDqy0Te6Xfe9hy1u1dSp1kIjUTJLLaOqdh"
    "KIlE89GTfnpe++zpo6dPB83aZ42nZ0/7j6tfg0McIQz/s8Fg8DXYhsli64MA+6zR0C8yhFG0mu4UedG2uPjT9cqXdG9FS7eVzbo9"
    "7ENrq95oxntDC2ixV07kq0Z8HgDh7HK42Mrf3YKOYtYioerrMnko2liXhM8KUo1iUAdfqKw6piLS4bU316c8V3c5vnzSMLjSwl80"
    "lS3FBSyNXQDtk3OSXcMugFVaXLXqT5+4a1l/9sxFPcLlevOJj8zOBRBszJfhxjS2nd5ajaSR1B9Rb0nDgsXp7FYBtO2PjhKcM+ck"
    "DSc8Xz6O9ni3tmcfE8F5HZq+eIr/6HcjPB1fffUVNXUG/ZJXuRTt5+dn3cpXX9Waje3a9uNmrd7crppOW00MkU1hZS82e/Sk6s6E"
    "XdDIrc9s17bAHJzdZ/SdnRnPYrt4nOnnVn9I6miqaSvMrD+FktMdpQSEo1v8wH7lnOE7E4THg8dP0yc4SM++ap7JYn1EtoYuWIwW"
    "sOIZTQp0S5YMngjbj2qPt7Guz6r+WAFJfOrSC1pPLZB6y+k2UDUef/nsyZf43f/q8bNnVa8ndutDP7wQfEpJzG9BN5HOe2DQCvQG"
    "SGBPpmIRQ2cR+9mTAkn/MoSfnf+CE9+QI+mf6yc+DXjypOGRj/nUgO7voUGjR3U+hkRvk20XCH71oumBsF1/VCA6TINXXVDc0cw9"
    "2F8GtOFJcPc+feye2EbSXS6mtrsBlA/Iu0Ab65+Ox+7p4Pk063KNxM9jc/tZzfxX36YDada00fi8MNyZQ2qUxgST3nao4zGzyQ+Y"
    "WdiCILKlSQaJYxApLOcTgPZCWfFbVyInBLon9I3yJd4miaLex5LH8XsBb3zz0HBJOYMlcsdw8k8qMxPxpLLsP/itlcl3pSO31oyf"
    "zEhD3h1DXEGg4JchSoTfE4tDVo+C32y8hy0Jvv/2ELAvbPHEb+iy/3ZnH4tAf3getNY/duPm/wJqhe1t"
)


def _unpack_bundle() -> None:
    pkg_dir = _Path(_tempfile.gettempdir()) / "smartnotebook_pkg"
    files = _json.loads(_zlib.decompress(_b64.b64decode("".join(_BUNDLE))).decode("utf-8"))
    for name, source in files.items():
        target = pkg_dir / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists() or target.read_text(encoding="utf-8") != source:
            target.write_text(source, encoding="utf-8")
    (pkg_dir / "data").mkdir(exist_ok=True)
    if str(pkg_dir) not in _sys.path:
        _sys.path.insert(0, str(pkg_dir))


_unpack_bundle()

from ui import chat, sidebar, sources, studio, styles  # noqa: E402
from ui.state import get_ai, get_db, show_flashes  # noqa: E402


def render_welcome() -> None:
    st.markdown(
        '<div class="sn-hero"><h1>Welcome to SmartNotebook <span style="color:#6366f1">AI</span></h1>'
        "<p>Upload your PDFs, Word documents and text files, ask questions with cited answers, "
        "and turn them into summaries, flashcards and quizzes.</p></div>",
        unsafe_allow_html=True,
    )
    features = [
        ("📚 Sources", "Upload PDF, DOCX and TXT files into separate notebooks."),
        ("💬 Grounded chat", "Answers come only from your documents, with page references."),
        ("🎓 Studio", "Summaries, key points, simple explanations, flashcards and quizzes."),
        ("🗒️ Notes", "Write your own notes and save AI answers for later."),
    ]
    cols = st.columns(len(features))
    for col, (title, text) in zip(cols, features):
        col.markdown(f'<div class="sn-feature"><b>{title}</b>{text}</div>', unsafe_allow_html=True)
    st.write("")
    st.info("👈 Create your first notebook in the sidebar to get started.")


def main() -> None:
    styles.inject()
    db = get_db()
    notebook_id = sidebar.render(db)
    if notebook_id is None:
        show_flashes()
        render_welcome()
        return

    notebook = db.get_notebook(notebook_id)
    ai = get_ai()

    docs_count = len(db.list_documents(notebook_id))
    notes_count = len(db.list_notes(notebook_id))
    st.markdown(
        f'<div class="sn-header-title">📓 {html.escape(notebook["name"])}</div>'
        f'<div class="sn-header-meta">{docs_count} source(s) · {notes_count} note(s)</div>',
        unsafe_allow_html=True,
    )
    if ai is None:
        st.warning(
            "AI features are off until a Gemini API key is configured — see **AI settings** in the sidebar.",
            icon="🔑",
        )
    show_flashes()

    col_sources, col_chat, col_studio = st.columns([1.05, 2, 1.45], gap="medium")
    with col_sources:
        selected_ids, docs = sources.render(db, ai, notebook_id)
    with col_chat:
        chat.render(db, ai, notebook_id, selected_ids, docs)
    with col_studio:
        studio.render(db, ai, notebook_id, selected_ids)


main()
