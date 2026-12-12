#include <vulkan/vulkan.h>

#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>
#ifdef __AVX2__
#include <immintrin.h>
#endif

using Clock = std::chrono::steady_clock;
constexpr uint32_t tile_size = 128;

void check(VkResult result) {
    if (result != VK_SUCCESS) {
        throw std::runtime_error("Vulkan error " + std::to_string(result));
    }
}

struct Buffer {
    VkBuffer buffer;
    VkDeviceMemory memory;
    void* mapped;
};

Buffer allocate(VkPhysicalDevice physical, VkDevice device, VkDeviceSize bytes) {
    VkBufferCreateInfo info{VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO};
    info.size = bytes;
    info.usage = VK_BUFFER_USAGE_STORAGE_BUFFER_BIT;
    Buffer result{};
    check(vkCreateBuffer(device, &info, nullptr, &result.buffer));
    VkMemoryRequirements requirements;
    VkPhysicalDeviceMemoryProperties properties;
    vkGetBufferMemoryRequirements(device, result.buffer, &requirements);
    vkGetPhysicalDeviceMemoryProperties(physical, &properties);
    VkMemoryAllocateInfo allocation{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};
    allocation.allocationSize = requirements.size;
    const auto flags = VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT | VK_MEMORY_PROPERTY_HOST_COHERENT_BIT;
    for (uint32_t slot = 0; slot < properties.memoryTypeCount; ++slot) {
        if ((requirements.memoryTypeBits & (1u << slot)) != 0 &&
            (properties.memoryTypes[slot].propertyFlags & flags) == flags) {
            allocation.memoryTypeIndex = slot;
            check(vkAllocateMemory(device, &allocation, nullptr, &result.memory));
            check(vkBindBufferMemory(device, result.buffer, result.memory, 0));
            check(vkMapMemory(device, result.memory, 0, bytes, 0, &result.mapped));
            return result;
        }
    }
    throw std::runtime_error("No host-visible coherent Vulkan storage buffer memory");
}

void cpu_filter(const std::vector<int32_t>& input, std::vector<uint32_t>& output) {
    const auto count = output.size();
    for (size_t index = 0; index < count; ++index) {
        const auto base = (index / tile_size) * (16 * tile_size) + (index % tile_size);
        int first = 0;
        int second = 0;
        int norm = 0;
        for (size_t j = 0; j < 8; ++j) {
            const int a = input[base + j * tile_size];
            const int b = input[base + (j + 8) * tile_size];
            first += a;
            second += b;
            norm += a * a + b * b;
        }
        output[index] = ((first | second) & 1) == 0 && norm % 6 == 0;
    }
}

// Eight candidates per vector. For ternary inputs the square is at most 1,
// so the only allowed norms are 0, 6 and 12.
void cpu_simd(const std::vector<int32_t>& input, std::vector<uint32_t>& output) {
#ifdef __AVX2__
    const auto count = output.size();
    const auto zero = _mm256_setzero_si256();
    const auto one = _mm256_set1_epi32(1);
    for (size_t index = 0; index < count; index += 8) {
        const auto base = (index / tile_size) * (16 * tile_size) + (index % tile_size);
        auto first = zero;
        auto second = zero;
        auto norm = zero;
        for (size_t j = 0; j < 8; ++j) {
            const auto a = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(&input[base + j * tile_size]));
            const auto b = _mm256_loadu_si256(reinterpret_cast<const __m256i*>(&input[base + (j + 8) * tile_size]));
            first = _mm256_add_epi32(first, a);
            second = _mm256_add_epi32(second, b);
            norm = _mm256_add_epi32(norm, _mm256_add_epi32(_mm256_mullo_epi32(a, a), _mm256_mullo_epi32(b, b)));
        }
        const auto even = _mm256_cmpeq_epi32(_mm256_and_si256(_mm256_or_si256(first, second), one), zero);
        const auto multiple = _mm256_or_si256(_mm256_cmpeq_epi32(norm, zero),
            _mm256_or_si256(_mm256_cmpeq_epi32(norm, _mm256_set1_epi32(6)),
                            _mm256_cmpeq_epi32(norm, _mm256_set1_epi32(12))));
        const auto valid = _mm256_and_si256(one, _mm256_and_si256(even, multiple));
        _mm256_storeu_si256(reinterpret_cast<__m256i*>(&output[index]), valid);
    }
#else
    cpu_filter(input, output);
#endif
}

double microseconds(Clock::time_point begin) {
    return std::chrono::duration<double, std::micro>(Clock::now() - begin).count();
}

double median(std::vector<double> samples) {
    std::sort(samples.begin(), samples.end());
    return samples[samples.size() / 2];
}

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: audit_gpu z3.spv\n";
        return 2;
    }
    std::ifstream file(argv[1], std::ios::binary | std::ios::ate);
    const auto size = file.tellg();
    if (size <= 0 || size % sizeof(uint32_t) != 0) {
        throw std::runtime_error("Invalid SPIR-V size");
    }
    std::vector<uint32_t> code(size / sizeof(uint32_t));
    file.seekg(0);
    if (!file.read(reinterpret_cast<char*>(code.data()), size)) {
        throw std::runtime_error("Could not read the SPIR-V module");
    }

    VkInstanceCreateInfo instance_info{VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO};
    VkInstance instance;
    check(vkCreateInstance(&instance_info, nullptr, &instance));
    uint32_t devices = 0;
    check(vkEnumeratePhysicalDevices(instance, &devices, nullptr));
    std::vector<VkPhysicalDevice> physicals(devices);
    check(vkEnumeratePhysicalDevices(instance, &devices, physicals.data()));
    const auto physical = physicals.at(0);
    VkPhysicalDeviceProperties properties;
    vkGetPhysicalDeviceProperties(physical, &properties);
    std::cout << properties.deviceName << '\n';
    uint32_t family_count;
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &family_count, nullptr);
    std::vector<VkQueueFamilyProperties> families(family_count);
    vkGetPhysicalDeviceQueueFamilyProperties(physical, &family_count, families.data());
    const uint32_t family = std::find_if(families.begin(), families.end(), [](const auto& queue) {
        return (queue.queueFlags & VK_QUEUE_COMPUTE_BIT) != 0;
    }) - families.begin();
    if (family >= families.size()) {
        throw std::runtime_error("No compute queue");
    }
    const float priority = 1.0;
    VkDeviceQueueCreateInfo queue_info{VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO};
    queue_info.queueFamilyIndex = family;
    queue_info.queueCount = 1;
    queue_info.pQueuePriorities = &priority;
    VkDeviceCreateInfo device_info{VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO};
    device_info.queueCreateInfoCount = 1;
    device_info.pQueueCreateInfos = &queue_info;
    VkDevice device;
    check(vkCreateDevice(physical, &device_info, nullptr, &device));
    VkQueue queue;
    vkGetDeviceQueue(device, family, 0, &queue);

    VkDescriptorSetLayoutBinding bindings[2]{};
    for (uint32_t slot = 0; slot < 2; ++slot) {
        bindings[slot] = {slot, VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 1, VK_SHADER_STAGE_COMPUTE_BIT, nullptr};
    }
    VkDescriptorSetLayoutCreateInfo layout_info{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};
    layout_info.bindingCount = 2;
    layout_info.pBindings = bindings;
    VkDescriptorSetLayout descriptor_layout;
    check(vkCreateDescriptorSetLayout(device, &layout_info, nullptr, &descriptor_layout));
    VkPushConstantRange constants{VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof(uint32_t)};
    VkPipelineLayoutCreateInfo pipeline_layout_info{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};
    pipeline_layout_info.setLayoutCount = 1;
    pipeline_layout_info.pSetLayouts = &descriptor_layout;
    pipeline_layout_info.pushConstantRangeCount = 1;
    pipeline_layout_info.pPushConstantRanges = &constants;
    VkPipelineLayout pipeline_layout;
    check(vkCreatePipelineLayout(device, &pipeline_layout_info, nullptr, &pipeline_layout));
    VkShaderModuleCreateInfo shader_info{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};
    shader_info.codeSize = code.size() * sizeof(uint32_t);
    shader_info.pCode = code.data();
    VkShaderModule shader;
    check(vkCreateShaderModule(device, &shader_info, nullptr, &shader));
    VkComputePipelineCreateInfo pipeline_info{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};
    pipeline_info.stage = {VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, nullptr, 0,
                           VK_SHADER_STAGE_COMPUTE_BIT, shader, "main", nullptr};
    pipeline_info.layout = pipeline_layout;
    VkPipeline pipeline;
    check(vkCreateComputePipelines(device, VK_NULL_HANDLE, 1, &pipeline_info, nullptr, &pipeline));
    VkDescriptorPoolSize pool_size{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, 2};
    VkDescriptorPoolCreateInfo pool_info{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};
    pool_info.maxSets = 1;
    pool_info.poolSizeCount = 1;
    pool_info.pPoolSizes = &pool_size;
    VkDescriptorPool pool;
    check(vkCreateDescriptorPool(device, &pool_info, nullptr, &pool));
    VkDescriptorSetAllocateInfo set_info{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};
    set_info.descriptorPool = pool;
    set_info.descriptorSetCount = 1;
    set_info.pSetLayouts = &descriptor_layout;
    VkDescriptorSet descriptors;
    check(vkAllocateDescriptorSets(device, &set_info, &descriptors));
    VkCommandPoolCreateInfo command_pool_info{VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO};
    command_pool_info.queueFamilyIndex = family;
    command_pool_info.flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT;
    VkCommandPool command_pool;
    check(vkCreateCommandPool(device, &command_pool_info, nullptr, &command_pool));
    VkCommandBufferAllocateInfo command_info{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};
    command_info.commandPool = command_pool;
    command_info.level = VK_COMMAND_BUFFER_LEVEL_PRIMARY;
    command_info.commandBufferCount = 1;
    VkCommandBuffer command;
    check(vkAllocateCommandBuffers(device, &command_info, &command));
    VkFenceCreateInfo fence_info{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};
    VkFence fence;
    check(vkCreateFence(device, &fence_info, nullptr, &fence));
    VkSubmitInfo submit{VK_STRUCTURE_TYPE_SUBMIT_INFO};
    submit.commandBufferCount = 1;
    submit.pCommandBuffers = &command;

    std::mt19937 rng(20261211);
    std::uniform_int_distribution<int32_t> draw(-1, 1);
    std::cout << "count,cpu_us,cpu_simd_us,dispatch_fence_us,gpu_with_copies_us,accepted\n";
    for (uint32_t count : {256, 4096, 65536, 1048576}) {
        std::vector<int32_t> input(16 * count);
        std::generate(input.begin(), input.end(), [&] { return draw(rng); });
        std::vector<uint32_t> cpu(count), simd(count), gpu(count);
        const auto input_bytes = input.size() * sizeof(int32_t);
        const auto output_bytes = gpu.size() * sizeof(uint32_t);
        const Buffer in = allocate(physical, device, input_bytes);
        const Buffer out = allocate(physical, device, output_bytes);
        VkDescriptorBufferInfo buffers[2]{{in.buffer, 0, input_bytes}, {out.buffer, 0, output_bytes}};
        VkWriteDescriptorSet writes[2]{};
        for (uint32_t slot = 0; slot < 2; ++slot) {
            writes[slot] = {VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET, nullptr, descriptors, slot, 0, 1,
                            VK_DESCRIPTOR_TYPE_STORAGE_BUFFER, nullptr, &buffers[slot], nullptr};
        }
        vkUpdateDescriptorSets(device, 2, writes, 0, nullptr);
        VkCommandBufferBeginInfo begin_info{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
        check(vkBeginCommandBuffer(command, &begin_info));
        vkCmdBindPipeline(command, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline);
        vkCmdBindDescriptorSets(command, VK_PIPELINE_BIND_POINT_COMPUTE, pipeline_layout, 0, 1,
                                &descriptors, 0, nullptr);
        vkCmdPushConstants(command, pipeline_layout, VK_SHADER_STAGE_COMPUTE_BIT, 0, sizeof(count), &count);
        vkCmdDispatch(command, count / tile_size, 1, 1);
        VkMemoryBarrier readback{VK_STRUCTURE_TYPE_MEMORY_BARRIER};
        readback.srcAccessMask = VK_ACCESS_SHADER_WRITE_BIT;
        readback.dstAccessMask = VK_ACCESS_HOST_READ_BIT;
        vkCmdPipelineBarrier(command, VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT, VK_PIPELINE_STAGE_HOST_BIT,
                             0, 1, &readback, 0, nullptr, 0, nullptr);
        check(vkEndCommandBuffer(command));

        std::vector<double> host, host_simd, submit_wait, total;
        for (int repeat = -3; repeat < 21; ++repeat) {
            const auto start_cpu = Clock::now();
            cpu_filter(input, cpu);
            const auto elapsed_cpu = microseconds(start_cpu);
            const auto start_simd = Clock::now();
            cpu_simd(input, simd);
            const auto elapsed_simd = microseconds(start_simd);
            check(vkResetFences(device, 1, &fence));
            const auto start = Clock::now();
            std::memcpy(in.mapped, input.data(), input_bytes);
            const auto dispatched = Clock::now();
            check(vkQueueSubmit(queue, 1, &submit, fence));
            check(vkWaitForFences(device, 1, &fence, VK_TRUE, UINT64_MAX));
            const auto elapsed_dispatch = microseconds(dispatched);
            std::memcpy(gpu.data(), out.mapped, output_bytes);
            const auto elapsed_total = microseconds(start);
            if (gpu != cpu || simd != cpu) {
                throw std::runtime_error("Vulkan, SIMD and reference CPU verdicts diverge");
            }
            if (repeat >= 0) {
                host.push_back(elapsed_cpu);
                host_simd.push_back(elapsed_simd);
                submit_wait.push_back(elapsed_dispatch);
                total.push_back(elapsed_total);
            }
        }
        std::cout << count << ',' << median(host) << ',' << median(host_simd)
                  << ',' << median(submit_wait) << ',' << median(total)
                  << ',' << std::count(cpu.begin(), cpu.end(), 1u) << '\n';
        check(vkResetCommandBuffer(command, 0));
        for (auto buffer : {in, out}) {
            vkUnmapMemory(device, buffer.memory);
            vkDestroyBuffer(device, buffer.buffer, nullptr);
            vkFreeMemory(device, buffer.memory, nullptr);
        }
    }
    vkDestroyFence(device, fence, nullptr);
    vkDestroyCommandPool(device, command_pool, nullptr);
    vkDestroyDescriptorPool(device, pool, nullptr);
    vkDestroyPipeline(device, pipeline, nullptr);
    vkDestroyShaderModule(device, shader, nullptr);
    vkDestroyPipelineLayout(device, pipeline_layout, nullptr);
    vkDestroyDescriptorSetLayout(device, descriptor_layout, nullptr);
    vkDestroyDevice(device, nullptr);
    vkDestroyInstance(instance, nullptr);
}
