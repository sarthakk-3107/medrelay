#!/bin/bash
set -e

echo "Generating gRPC stubs from proto files..."

python -m grpc_tools.protoc \
    -I proto/ \
    --python_out=proto/ \
    --grpc_python_out=proto/ \
    proto/patient.proto \
    proto/appointment.proto \
    proto/lab_result.proto \
    proto/billing.proto \
    proto/ai_service.proto

# Fix imports in generated gRPC files
# protoc generates "import X_pb2" but we need "from proto import X_pb2"
if [[ "$OSTYPE" == "darwin"* ]]; then
    # macOS sed requires empty string after -i
    sed -i '' 's/^import \(.*\)_pb2/from proto import \1_pb2/' proto/*_pb2_grpc.py
else
    sed -i 's/^import \(.*\)_pb2/from proto import \1_pb2/' proto/*_pb2_grpc.py
fi

echo "Done! Generated stubs in proto/"
ls -la proto/*_pb2*.py
