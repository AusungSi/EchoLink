package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.QueryWrapper;
import com.ruoyi.common.core.controller.BaseController;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.system.domain.AnaDataSet;
import com.ruoyi.system.domain.AnaImage;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.service.AnaDataSetService;
import com.ruoyi.system.service.AnaImageService;
import com.ruoyi.system.service.IAnaPatientService;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.common.core.domain.model.LoginUser;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;
import java.util.List;
import java.util.Objects;

/** Dataset-scoped image identity endpoint used by the new workflow importer/indexer. */
@RestController
@RequestMapping("/patient/image")
public class AnaImageController extends BaseController {
    @Resource
    private AnaImageService anaImageService;
    @Resource
    private AnaDataSetService anaDataSetService;
    @Resource
    private IAnaPatientService anaPatientService;
    @Resource
    private TokenService tokenService;

    @PreAuthorize("@ss.hasPermi('patient:patient:add') and @ss.hasPermi('anaDataSet')")
    @PostMapping("/workflowImage")
    public AjaxResult ensureWorkflowImage(@RequestBody AnaImage input, HttpServletRequest request) {
        if (input == null || input.getDataSet() == null || input.getCaseIndex() == null ||
                !input.getCaseIndex().matches("[A-Za-z0-9_-]{1,64}") ||
                input.getRelativePath() == null || input.getRelativePath().isEmpty() ||
                input.getRelativePath().length() > 1024 || input.getRelativePath().startsWith("/") ||
                input.getRelativePath().contains("\\") || input.getRelativePath().contains("..") ||
                input.getFileName() == null || input.getFileName().isEmpty() ||
                input.getModality() == null || !input.getModality().matches("US|CEUS|PARA")) {
            return error("无效的影像登记信息");
        }
        LoginUser user = tokenService.getLoginUser(request);
        AnaDataSet dataset = anaDataSetService.getBaseMapper().selectById(input.getDataSet());
        if (dataset == null || !Objects.equals(dataset.getUserId(), user.getUserId())) {
            return new AjaxResult(403, "无权向该数据集登记影像");
        }
        List<AnaPatient> patients = anaPatientService.list(new QueryWrapper<AnaPatient>()
                .eq("data_set", input.getDataSet())
                .eq("case_index", input.getCaseIndex())
                .eq("del_flag", "0")
                .last("LIMIT 2"));
        if (patients.isEmpty()) return error("案例不存在，请先登记案例");
        if (patients.size() > 1) return error("案例编号在当前数据集中不唯一");
        AnaPatient patient = patients.get(0);
        if (input.getPatientId() != null && !Objects.equals(input.getPatientId(), patient.getId())) {
            return error("影像与案例不匹配");
        }
        input.setPatientId(patient.getId());
        input.setAnnotationState(input.getAnnotationState() == null ? "0" : input.getAnnotationState());
        AnaImage saved = anaImageService.upsertWorkflowImage(input);
        return success(saved);
    }
}

