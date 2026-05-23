/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2024/6/4
 * @Time        : 上午9:42
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.ruoyi.common.core.domain.AjaxResult;
import com.ruoyi.common.core.domain.model.LoginUser;
import com.ruoyi.framework.web.service.TokenService;
import com.ruoyi.system.domain.AnaDataSet;
import com.ruoyi.system.domain.AnaPatient;
import com.ruoyi.system.domain.DataViewStatistic;
import com.ruoyi.system.domain.TaskConfig;
import com.ruoyi.system.service.AnaDataSetService;
import com.ruoyi.system.service.IAnaPatientService;
import io.swagger.annotations.Api;
import lombok.extern.slf4j.Slf4j;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.annotation.Resource;
import javax.servlet.http.HttpServletRequest;

@Slf4j
@Api
@RestController
@RequestMapping("/statistic")
public class StatisticController {

    @Resource
    private AnaDataSetService anaDataSetService;
    @Resource
    private IAnaPatientService anaPatientService;
    @Resource
    private TokenService tokenService;
    @GetMapping("dataView")
    public AjaxResult getDataViewStatistic(HttpServletRequest request) {
        DataViewStatistic dataViewStatistic = new DataViewStatistic();
        LoginUser user = tokenService.getLoginUser(request);
        LambdaQueryWrapper<AnaDataSet> anaDataSetLambdaQueryWrapper = new LambdaQueryWrapper<>();
        anaDataSetLambdaQueryWrapper.eq(AnaDataSet::getUserId,user.getUserId());
        dataViewStatistic.setDatasetNum(anaDataSetService.count(anaDataSetLambdaQueryWrapper));

        LambdaQueryWrapper<AnaPatient> anaPatientLambdaQueryWrapper = new LambdaQueryWrapper<>();
        dataViewStatistic.setCaseNum(anaPatientService.count(anaPatientLambdaQueryWrapper));
        return AjaxResult.success(dataViewStatistic);
    }
}
