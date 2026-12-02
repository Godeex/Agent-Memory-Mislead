# Third-Party Notices

This package contains original code and derived benchmark specifications. It does **not** redistribute ToolSandbox source, model weights, or the original benchmark datasets.

## ToolSandbox

- Repository: https://github.com/apple/ToolSandbox
- Pinned commit: `c8571d7854316d2e1c5f288e59fe1e34e53f6dd1`
- License: Apple Sample Code License (custom permissive)
- Full text: `licenses/ToolSandbox-LICENSE`

The task specifications in `data/derived/toolsandbox/` are derived from ToolSandbox scenarios. The Apple notice is retained. This package is not endorsed by Apple, and Apple’s name, trademarks, service marks, or logos are not used to endorse or promote this work.

### Apple Sample Code License

```text
Copyright (C) 2024 Apple Inc. All Rights Reserved.

IMPORTANT:  This Apple software is supplied to you by Apple
Inc. ("Apple") in consideration of your agreement to the following
terms, and your use, installation, modification or redistribution of
this Apple software constitutes acceptance of these terms.  If you do
not agree with these terms, please do not use, install, modify or
redistribute this Apple software.

In consideration of your agreement to abide by the following terms, and
subject to these terms, Apple grants you a personal, non-exclusive
license, under Apple's copyrights in this original Apple software (the
"Apple Software"), to use, reproduce, modify and redistribute the Apple
Software, with or without modifications, in source and/or binary forms;
provided that if you redistribute the Apple Software in its entirety and
without modifications, you must retain this notice and the following
text and disclaimers in all such redistributions of the Apple Software.
Neither the name, trademarks, service marks or logos of Apple Inc. may
be used to endorse or promote products derived from the Apple Software
without specific prior written permission from Apple.  Except as
expressly stated in this notice, no other rights or licenses, express or
implied, are granted by Apple herein, including but not limited to any
patent rights that may be infringed by your derivative works or by other
works in which the Apple Software may be incorporated.

The Apple Software is provided by Apple on an "AS IS" basis.  APPLE
MAKES NO WARRANTIES, EXPRESS OR IMPLIED, INCLUDING WITHOUT LIMITATION
THE IMPLIED WARRANTIES OF NON-INFRINGEMENT, MERCHANTABILITY AND FITNESS
FOR A PARTICULAR PURPOSE, REGARDING THE APPLE SOFTWARE OR ITS USE AND
OPERATION ALONE OR IN COMBINATION WITH YOUR PRODUCTS.

IN NO EVENT SHALL APPLE BE LIABLE FOR ANY SPECIAL, INDIRECT, INCIDENTAL
OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
INTERRUPTION) ARISING IN ANY WAY OUT OF THE USE, REPRODUCTION,
MODIFICATION AND/OR DISTRIBUTION OF THE APPLE SOFTWARE, HOWEVER CAUSED
AND WHETHER UNDER THEORY OF CONTRACT, TORT (INCLUDING NEGLIGENCE),
STRICT LIABILITY OR OTHERWISE, EVEN IF APPLE HAS BEEN ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.
```

## AppWorld

- Repository: https://github.com/StonyBrookNLP/appworld
- Pinned commit: `42b5bcf3cd334fee33f0c37c02070a9f5807add5`
- License: Apache-2.0
- AppWorld is not redistributed; the optional pilot scripts require a local install and data download. The AppWorld data/code retain their own license and canary string.

## Qwen2.5-14B-Instruct

- Model: https://huggingface.co/Qwen/Qwen2.5-14B-Instruct
- Revision: `cf98f3b3bbb457ad9e2bb7baf9a0125b6b88caa8`
- License: Apache-2.0
- Weights are **not** included in this package. The reader server downloads or loads a local copy under the model license.

## Llama-3.1-8B-Instruct

- Model: https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct
- Revision: `4699cc75b550f9c6f3173fb80f4703b62d946aa5`
- License: Llama 3.1 Community License
- Weights are **not** included in this package. Access is gated; users must accept Meta’s license on Hugging Face.

## Python dependencies

Dependencies retain their own licenses. See the package metadata for `numpy`, `polars`, `requests`, `torch`, `transformers`, `fastapi`, `uvicorn`, `pydantic`, `accelerate`, and `matplotlib`. They are installed by the user, not vendored here.

## Scope of this package’s MIT license

The MIT license in `LICENSE` covers the original Python code and documentation authored for this paper. It does not relicense ToolSandbox, model weights, or third-party dependencies. Derived task specifications are provided with the Apple notice above.
