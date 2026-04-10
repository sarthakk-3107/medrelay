FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Generate gRPC stubs
RUN python -m grpc_tools.protoc \
    -I proto/ \
    --python_out=proto/ \
    --grpc_python_out=proto/ \
    proto/patient.proto \
    proto/appointment.proto \
    proto/lab_result.proto \
    proto/billing.proto \
    proto/ai_service.proto

# Fix imports in generated files (proto package)
RUN sed -i 's/^import \(.*\)_pb2/from proto import \1_pb2/' proto/*_pb2_grpc.py
